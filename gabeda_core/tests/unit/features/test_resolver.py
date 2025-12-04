"""
Tests for gabeda DependencyResolver module

AC#5: Dependency Resolution Tests
- Test DFS algorithm for dependency resolution
- Test execution sequence (topological order)
- Test input column collection
- Test external data column extraction

Story: 4.5-2-standalone-engine-test-suite
"""
import numpy as np
import pytest
from gabeda.features.resolver import DependencyResolver
from gabeda.features.store import FeatureStore


@pytest.fixture
def store():
    """Create an empty FeatureStore."""
    return FeatureStore()


@pytest.fixture
def resolver(store):
    """Create a DependencyResolver with an empty store."""
    return DependencyResolver(store)


class TestDependencyResolverInitialization:
    """Tests for DependencyResolver initialization."""

    def test_resolver_instantiation(self, resolver):
        """DependencyResolver should instantiate with a FeatureStore."""
        assert resolver is not None
        assert resolver.store is not None

    def test_resolver_has_required_methods(self, resolver):
        """DependencyResolver should have required methods."""
        assert hasattr(resolver, "resolve_dependencies")
        assert hasattr(resolver, "_resolve_feature")
        assert callable(resolver.resolve_dependencies)


class TestSimpleDependencyResolution:
    """Tests for simple dependency resolution scenarios."""

    def test_resolve_available_column(self, resolver, store):
        """Feature that is an available column should be added to input_cols."""
        available_cols = ["in_quantity", "in_price_total"]

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["in_quantity"],
            available_cols=available_cols,
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",  # Won't be used for available columns
        )

        assert "in_quantity" in input_cols
        assert len(exec_seq) == 0  # No features to execute (just input column)

    def test_resolve_stored_feature_without_dependencies(self, resolver, store):
        """Feature without dependencies should be added to exec_seq."""
        # Store a simple feature
        store.store_feature("constant_value", lambda: 42)

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["constant_value"],
            available_cols=["in_quantity"],
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
        )

        assert "constant_value" in exec_seq

    def test_resolve_stored_feature_with_single_dependency(self, resolver, store):
        """Feature with one dependency should resolve in correct order."""
        # Store features
        store.store_feature("doubled_qty", lambda in_quantity: in_quantity * 2)

        available_cols = ["in_quantity", "in_price_total"]

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["doubled_qty"],
            available_cols=available_cols,
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
        )

        # in_quantity should be in input_cols (dependency)
        assert "in_quantity" in input_cols
        # doubled_qty should be in exec_seq
        assert "doubled_qty" in exec_seq


class TestDFSAlgorithm:
    """Tests for the DFS (Depth-First Search) algorithm."""

    def test_dfs_resolves_dependencies_in_order(self, resolver, store):
        """DFS should resolve dependencies before dependent features."""
        # Store a chain: C depends on B, B depends on A
        store.store_feature("feature_a", lambda in_quantity: in_quantity * 2)
        store.store_feature("feature_b", lambda feature_a: feature_a + 10)
        store.store_feature("feature_c", lambda feature_b: feature_b * 3)

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["feature_c"],
            available_cols=["in_quantity"],
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
        )

        # Order should be A -> B -> C (dependencies first)
        assert exec_seq.index("feature_a") < exec_seq.index("feature_b")
        assert exec_seq.index("feature_b") < exec_seq.index("feature_c")

    def test_dfs_handles_diamond_dependency(self, resolver, store):
        """DFS should handle diamond-shaped dependency graph."""
        # Diamond: D depends on B and C, both B and C depend on A
        #       A
        #      / \
        #     B   C
        #      \ /
        #       D
        store.store_feature("feat_a", lambda in_quantity: in_quantity)
        store.store_feature("feat_b", lambda feat_a: feat_a * 2)
        store.store_feature("feat_c", lambda feat_a: feat_a + 1)
        store.store_feature("feat_d", lambda feat_b, feat_c: feat_b + feat_c)

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["feat_d"],
            available_cols=["in_quantity"],
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
        )

        # A must come before B and C, both B and C must come before D
        assert exec_seq.index("feat_a") < exec_seq.index("feat_b")
        assert exec_seq.index("feat_a") < exec_seq.index("feat_c")
        assert exec_seq.index("feat_b") < exec_seq.index("feat_d")
        assert exec_seq.index("feat_c") < exec_seq.index("feat_d")

    def test_dfs_no_duplicates_in_exec_seq(self, resolver, store):
        """DFS should not add duplicate features to exec_seq."""
        # Both B and C depend on A
        store.store_feature("feat_a", lambda in_quantity: in_quantity)
        store.store_feature("feat_b", lambda feat_a: feat_a * 2)
        store.store_feature("feat_c", lambda feat_a: feat_a + 1)

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["feat_b", "feat_c"],  # Both depend on A
            available_cols=["in_quantity"],
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
        )

        # A should appear only once
        assert exec_seq.count("feat_a") == 1


class TestTopologicalOrder:
    """Tests for topological ordering of execution sequence."""

    def test_execution_sequence_is_topologically_sorted(self, resolver, store):
        """Execution sequence should be in valid topological order."""
        # Create a more complex dependency graph
        store.store_feature("sum_qty", lambda in_quantity: np.sum(in_quantity))
        store.store_feature("sum_price", lambda in_price_total: np.sum(in_price_total))
        store.store_feature("avg_price", lambda sum_price, sum_qty: sum_price / sum_qty)
        store.store_feature("final", lambda avg_price: avg_price * 100)

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["final"],
            available_cols=["in_quantity", "in_price_total"],
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
        )

        # Verify topological order: dependencies appear before dependents
        for i, feature in enumerate(exec_seq):
            feat_def = store.get_feature(feature)
            if callable(feat_def):
                # Get dependencies from function arguments
                deps = list(feat_def.__code__.co_varnames)[
                    : feat_def.__code__.co_argcount
                ]
                for dep in deps:
                    if dep in exec_seq:
                        # Dependency must come before this feature
                        assert (
                            exec_seq.index(dep) < i
                        ), f"Dependency {dep} should come before {feature}"


class TestInputColumnCollection:
    """Tests for input column collection."""

    def test_collects_all_required_input_columns(self, resolver, store):
        """Should collect all columns needed from input data."""
        store.store_feature(
            "revenue", lambda in_quantity, in_price_total: in_quantity * in_price_total
        )

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["revenue"],
            available_cols=["in_quantity", "in_price_total", "in_product_id"],
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
        )

        assert "in_quantity" in input_cols
        assert "in_price_total" in input_cols
        # in_product_id not used, shouldn't be in input_cols
        assert "in_product_id" not in input_cols

    def test_excludes_group_by_from_dependencies(self, resolver, store):
        """Group by columns should not be added to dependencies."""
        store.store_feature(
            "sum_qty", lambda in_product_id, in_quantity: np.sum(in_quantity)
        )

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["sum_qty"],
            available_cols=["in_product_id", "in_quantity"],
            group_by=["in_product_id"],  # This is the group by column
            model="test_model",
            base_path="nonexistent_path",
        )

        # in_quantity should be in input_cols
        assert "in_quantity" in input_cols


class TestExternalDataColumns:
    """Tests for external data column extraction."""

    def test_extracts_external_columns(self, resolver, store):
        """Should extract external columns from input_cols."""
        # Feature that uses an external column
        store.store_feature(
            "with_external",
            lambda in_quantity, daily_attrs_count: in_quantity * daily_attrs_count,
        )

        external_data = {
            "daily_attrs": {"source": "daily_attrs", "join_on": ["dt_date"]}
        }

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["with_external"],
            available_cols=["in_quantity", "daily_attrs_count"],  # Assume merged
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
            external_data=external_data,
        )

        assert "daily_attrs_count" in input_cols
        # External columns tracking
        assert "list" in ext_cols
        assert "dict" in ext_cols

    def test_no_external_data_returns_empty_ext_cols(self, resolver, store):
        """Without external_data config, ext_cols should be empty."""
        store.store_feature("simple", lambda in_quantity: in_quantity * 2)

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["simple"],
            available_cols=["in_quantity"],
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
            external_data=None,
        )

        assert ext_cols["list"] == []
        assert ext_cols["dict"] == {}


class TestFeatureNotFound:
    """Tests for handling features not found in store or filesystem."""

    def test_unknown_feature_added_to_input_cols(self, resolver, store):
        """Feature not in store or filesystem should be added to input_cols."""
        # No features stored, request an unknown feature
        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["unknown_feature"],
            available_cols=["in_quantity"],
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",  # Filesystem lookup will fail
        )

        # Unknown feature should be added to input_cols (assumed to be input column)
        assert "unknown_feature" in input_cols
        # Should not be in exec_seq (no definition to execute)
        assert "unknown_feature" not in exec_seq


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_empty_output_cols(self, resolver, store):
        """Empty output_cols should return empty results."""
        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=[],
            available_cols=["in_quantity"],
            group_by=[],
            model="test_model",
            base_path="nonexistent_path",
        )

        assert len(input_cols) == 0
        assert len(exec_seq) == 0

    def test_group_by_none_handled(self, resolver, store):
        """group_by=None should be handled gracefully."""
        store.store_feature("doubled", lambda in_quantity: in_quantity * 2)

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["doubled"],
            available_cols=["in_quantity"],
            group_by=None,  # None instead of list
            model="test_model",
            base_path="nonexistent_path",
        )

        assert "in_quantity" in input_cols
        assert "doubled" in exec_seq

    def test_group_by_empty_string_handled(self, resolver, store):
        """group_by='' should be handled gracefully."""
        store.store_feature("doubled", lambda in_quantity: in_quantity * 2)

        input_cols, exec_seq, ext_cols = resolver.resolve_dependencies(
            output_cols=["doubled"],
            available_cols=["in_quantity"],
            group_by="",  # Empty string instead of list
            model="test_model",
            base_path="nonexistent_path",
        )

        assert "doubled" in exec_seq


class TestFeatureStore:
    """Tests for FeatureStore used by DependencyResolver."""

    def test_store_and_retrieve_feature(self, store):
        """Should store and retrieve feature definitions."""

        def my_feature(x):
            return x * 2

        store.store_feature("my_feature", my_feature)

        retrieved = store.get_feature("my_feature")
        assert retrieved is my_feature

    def test_has_feature(self, store):
        """has_feature should return correct status."""
        store.store_feature("exists", lambda x: x)

        assert store.has_feature("exists")
        assert not store.has_feature("does_not_exist")

    def test_clear_features(self, store):
        """clear should remove all features."""
        store.store_feature("feat1", lambda x: x)
        store.store_feature("feat2", lambda x: x * 2)

        store.clear()

        assert not store.has_feature("feat1")
        assert not store.has_feature("feat2")

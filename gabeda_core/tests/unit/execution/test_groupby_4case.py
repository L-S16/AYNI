"""
CRITICAL: Tests for gabeda GroupByProcessor 4-Case Logic

AC#3: 4-Case Logic Validation Tests
This is the MOST CRITICAL test file in the gabeda_core test suite.

The 4-case logic enables filters to use attributes (Case 2) - a key innovation
that requires single-loop execution. Any modification that breaks this logic
would be a critical regression.

4-Case Logic Summary:
=====================
Case 1: Filter (standard)
    - in_flg=True, out_flg=False, groupby_flg=False
    - Reads ONLY from data_in
    - Stored in data_in

Case 2: Filter (using attributes) - THE KEY INNOVATION
    - in_flg=True, out_flg=True, groupby_flg=False
    - Reads from BOTH data_in AND agg_results
    - Stored in data_in
    - ENABLED by single-loop execution

Case 3: Attribute (with aggregation)
    - groupby_flg=True (regardless of in_flg/out_flg)
    - Has aggregation keywords
    - Stored in agg_results

Case 4: Attribute (composition)
    - in_flg=False, groupby_flg=False
    - Uses ONLY other attributes
    - Stored in agg_results

Decision Logic: if in_flg and not groupby_flg -> FILTER else -> ATTRIBUTE

Story: 4.5-2-standalone-engine-test-suite
"""
import numpy as np
import pandas as pd
import pytest
from gabeda.execution.calculator import FeatureCalculator
from gabeda.execution.groupby import GroupByProcessor
from gabeda.features.detector import FeatureTypeDetector


@pytest.fixture
def processor():
    """Create GroupByProcessor with real calculator and detector."""
    calculator = FeatureCalculator()
    detector = FeatureTypeDetector()
    return GroupByProcessor(calculator, detector)


@pytest.fixture
def sample_group_df():
    """Sample group DataFrame for testing."""
    return pd.DataFrame(
        {
            "in_product_id": ["PROD-A", "PROD-A", "PROD-A"],
            "in_quantity": [5, 3, 2],
            "in_price_total": [25000, 15000, 10000],
        }
    )


class TestGroupByProcessorInitialization:
    """Tests for GroupByProcessor initialization."""

    def test_processor_instantiation(self, processor):
        """GroupByProcessor should instantiate with calculator and detector."""
        assert processor is not None
        assert processor.calculator is not None
        assert processor.detector is not None

    def test_processor_has_required_methods(self, processor):
        """GroupByProcessor should have required methods."""
        assert hasattr(processor, "process_group")
        assert hasattr(processor, "process_all_groups")
        assert callable(processor.process_group)
        assert callable(processor.process_all_groups)


class TestCase1StandardFilter:
    """Tests for Case 1: Filter (standard) - in_flg=True, out_flg=False, groupby_flg=False"""

    def test_case1_filter_uses_only_data_in(self, processor, sample_group_df):
        """Case 1: Filter should read ONLY from data_in columns."""
        # Feature: is_high_quantity = quantity > 3
        # Uses ONLY in_quantity from data_in
        cfg_model = {
            "exec_seq": ["is_high_quantity"],
            "feature_funcs": {"is_high_quantity": lambda qty: qty > 3},
            "feature_args": {"is_high_quantity": ["in_quantity"]},
            "feature_groupby_flg": {
                "is_high_quantity": False  # No aggregation
            },
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # Should be stored in data_in, not agg_results
        assert "is_high_quantity" in result["data_in"].columns
        assert "is_high_quantity" not in result["agg_results"]
        assert "is_high_quantity" in result["filters_calculated"]

    def test_case1_filter_produces_row_level_output(self, processor, sample_group_df):
        """Case 1: Filter should produce one value per row."""
        cfg_model = {
            "exec_seq": ["is_high_quantity"],
            "feature_funcs": {"is_high_quantity": lambda qty: qty > 3},
            "feature_args": {"is_high_quantity": ["in_quantity"]},
            "feature_groupby_flg": {"is_high_quantity": False},
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # Should have same number of rows as input
        assert len(result["data_in"]["is_high_quantity"]) == len(sample_group_df)

        # Verify values: [5 > 3, 3 > 3, 2 > 3] = [True, False, False]
        expected = [True, False, False]
        assert result["data_in"]["is_high_quantity"].tolist() == expected


class TestCase2FilterUsingAttributes:
    """
    Tests for Case 2: Filter (using attributes) - THE KEY INNOVATION
    in_flg=True, out_flg=True, groupby_flg=False

    This is the critical case that enables filters to use aggregated values.
    """

    def test_case2_filter_can_use_attributes(self, processor, sample_group_df):
        """Case 2: Filter should be able to read from agg_results."""
        # First compute an attribute: avg_quantity = mean(in_quantity)
        # Then use it in filter: is_above_avg = quantity > avg_quantity
        cfg_model = {
            "exec_seq": ["avg_quantity", "is_above_avg"],
            "feature_funcs": {
                "avg_quantity": lambda qty: np.mean(qty),  # Attribute (aggregation)
                "is_above_avg": lambda qty, avg: qty > avg,  # Filter using attribute
            },
            "feature_args": {
                "avg_quantity": ["in_quantity"],
                "is_above_avg": ["in_quantity", "avg_quantity"],
            },
            "feature_groupby_flg": {
                "avg_quantity": True,  # Has aggregation -> Attribute
                "is_above_avg": False,  # No aggregation -> But uses avg_quantity
            },
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # avg_quantity should be in agg_results
        assert "avg_quantity" in result["agg_results"]
        # avg(5, 3, 2) = 3.33...
        assert abs(result["agg_results"]["avg_quantity"] - 10 / 3) < 0.01

        # is_above_avg should be in data_in (filter column)
        assert "is_above_avg" in result["data_in"].columns
        assert "is_above_avg" in result["filters_calculated"]

        # Verify: [5 > 3.33, 3 > 3.33, 2 > 3.33] = [True, False, False]
        expected = [True, False, False]
        assert result["data_in"]["is_above_avg"].tolist() == expected

    def test_case2_enabled_by_single_loop(self, processor, sample_group_df):
        """Case 2: Single-loop execution enables filters to use prior attributes."""
        # This test verifies that the single-loop pattern works correctly
        # by having a filter use an attribute computed earlier in the same loop

        cfg_model = {
            "exec_seq": ["total_revenue", "pct_of_total"],
            "feature_funcs": {
                "total_revenue": lambda price: np.sum(price),  # Attribute
                "pct_of_total": lambda price, total: (price / total)
                * 100,  # Filter using attribute
            },
            "feature_args": {
                "total_revenue": ["in_price_total"],
                "pct_of_total": ["in_price_total", "total_revenue"],
            },
            "feature_groupby_flg": {"total_revenue": True, "pct_of_total": False},
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # total_revenue = 25000 + 15000 + 10000 = 50000
        assert result["agg_results"]["total_revenue"] == 50000

        # pct_of_total = [25000/50000*100, 15000/50000*100, 10000/50000*100]
        #              = [50%, 30%, 20%]
        expected = [50.0, 30.0, 20.0]
        actual = result["data_in"]["pct_of_total"].tolist()
        assert [round(v, 1) for v in actual] == expected


class TestCase3AttributeWithAggregation:
    """Tests for Case 3: Attribute (with aggregation) - groupby_flg=True"""

    def test_case3_attribute_with_sum(self, processor, sample_group_df):
        """Case 3: Attribute with sum aggregation."""
        cfg_model = {
            "exec_seq": ["total_quantity"],
            "feature_funcs": {"total_quantity": lambda qty: np.sum(qty)},
            "feature_args": {"total_quantity": ["in_quantity"]},
            "feature_groupby_flg": {
                "total_quantity": True  # Has aggregation
            },
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # Should be in agg_results, not data_in
        assert "total_quantity" in result["agg_results"]
        assert "total_quantity" not in result["data_in"].columns
        assert "total_quantity" not in result["filters_calculated"]

        # total = 5 + 3 + 2 = 10
        assert result["agg_results"]["total_quantity"] == 10

    def test_case3_attribute_with_mean(self, processor, sample_group_df):
        """Case 3: Attribute with mean aggregation."""
        cfg_model = {
            "exec_seq": ["avg_price"],
            "feature_funcs": {"avg_price": lambda price: np.mean(price)},
            "feature_args": {"avg_price": ["in_price_total"]},
            "feature_groupby_flg": {"avg_price": True},
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # avg = (25000 + 15000 + 10000) / 3 = 16666.67
        expected_avg = 50000 / 3
        assert abs(result["agg_results"]["avg_price"] - expected_avg) < 0.01

    def test_case3_groupby_flg_overrides_in_flg(self, processor, sample_group_df):
        """Case 3: groupby_flg=True should ALWAYS produce attribute, even if in_flg=True."""
        # Feature uses input column (in_flg=True) but has aggregation (groupby_flg=True)
        # Decision: groupby_flg takes precedence -> ATTRIBUTE
        cfg_model = {
            "exec_seq": ["max_quantity"],
            "feature_funcs": {
                "max_quantity": lambda qty: np.max(qty)  # Uses input but aggregates
            },
            "feature_args": {
                "max_quantity": ["in_quantity"]  # From input (in_flg=True)
            },
            "feature_groupby_flg": {
                "max_quantity": True  # Has aggregation -> ATTRIBUTE
            },
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # Should be attribute despite reading from input
        assert "max_quantity" in result["agg_results"]
        assert "max_quantity" not in result["filters_calculated"]
        assert result["agg_results"]["max_quantity"] == 5  # max(5, 3, 2)


class TestCase4AttributeComposition:
    """Tests for Case 4: Attribute (composition) - in_flg=False, groupby_flg=False"""

    def test_case4_attribute_using_other_attributes(self, processor, sample_group_df):
        """Case 4: Attribute composed from other attributes."""
        # First compute attributes, then compose them
        cfg_model = {
            "exec_seq": ["total_revenue", "total_quantity", "avg_unit_price"],
            "feature_funcs": {
                "total_revenue": lambda price: np.sum(price),
                "total_quantity": lambda qty: np.sum(qty),
                "avg_unit_price": lambda rev, qty: rev / qty if qty > 0 else 0,
            },
            "feature_args": {
                "total_revenue": ["in_price_total"],
                "total_quantity": ["in_quantity"],
                "avg_unit_price": [
                    "total_revenue",
                    "total_quantity",
                ],  # Uses ONLY attributes
            },
            "feature_groupby_flg": {
                "total_revenue": True,
                "total_quantity": True,
                "avg_unit_price": False,  # No aggregation, but uses only attributes
            },
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # All should be attributes
        assert "total_revenue" in result["agg_results"]
        assert "total_quantity" in result["agg_results"]
        assert "avg_unit_price" in result["agg_results"]

        # avg_unit_price = 50000 / 10 = 5000
        assert result["agg_results"]["avg_unit_price"] == 5000


class TestDecisionLogic:
    """Tests for the decision logic: if in_flg and not groupby_flg -> FILTER else -> ATTRIBUTE"""

    def test_decision_in_flg_true_groupby_false_is_filter(
        self, processor, sample_group_df
    ):
        """in_flg=True, groupby_flg=False -> FILTER"""
        cfg_model = {
            "exec_seq": ["doubled_qty"],
            "feature_funcs": {"doubled_qty": lambda qty: qty * 2},
            "feature_args": {
                "doubled_qty": ["in_quantity"]  # in_flg=True
            },
            "feature_groupby_flg": {
                "doubled_qty": False  # groupby_flg=False
            },
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # Should be FILTER
        assert "doubled_qty" in result["filters_calculated"]
        assert "doubled_qty" in result["data_in"].columns

    def test_decision_in_flg_true_groupby_true_is_attribute(
        self, processor, sample_group_df
    ):
        """in_flg=True, groupby_flg=True -> ATTRIBUTE"""
        cfg_model = {
            "exec_seq": ["sum_qty"],
            "feature_funcs": {"sum_qty": lambda qty: np.sum(qty)},
            "feature_args": {
                "sum_qty": ["in_quantity"]  # in_flg=True
            },
            "feature_groupby_flg": {
                "sum_qty": True  # groupby_flg=True
            },
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # Should be ATTRIBUTE
        assert "sum_qty" in result["agg_results"]
        assert "sum_qty" not in result["filters_calculated"]

    def test_decision_in_flg_false_groupby_false_is_attribute(
        self, processor, sample_group_df
    ):
        """in_flg=False, groupby_flg=False -> ATTRIBUTE (Case 4)"""
        cfg_model = {
            "exec_seq": ["sum_qty", "doubled_sum"],
            "feature_funcs": {
                "sum_qty": lambda qty: np.sum(qty),
                "doubled_sum": lambda s: s * 2,  # Uses only attribute (in_flg=False)
            },
            "feature_args": {
                "sum_qty": ["in_quantity"],
                "doubled_sum": ["sum_qty"],  # From agg_results only
            },
            "feature_groupby_flg": {
                "sum_qty": True,
                "doubled_sum": False,  # No aggregation, in_flg=False
            },
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # doubled_sum should be ATTRIBUTE (Case 4)
        assert "doubled_sum" in result["agg_results"]
        assert "doubled_sum" not in result["filters_calculated"]
        assert result["agg_results"]["doubled_sum"] == 20  # (5+3+2) * 2


class TestSingleLoopExecution:
    """Tests verifying single-loop execution pattern."""

    def test_features_processed_in_exec_seq_order(self, processor, sample_group_df):
        """Features should be processed in exec_seq order."""
        execution_order = []

        def make_func(name, op):
            def func(*args):
                execution_order.append(name)
                return op(*args)

            return func

        cfg_model = {
            "exec_seq": ["first", "second", "third"],
            "feature_funcs": {
                "first": make_func("first", lambda qty: np.sum(qty)),
                "second": make_func("second", lambda f: f * 2),
                "third": make_func("third", lambda s: s + 100),
            },
            "feature_args": {
                "first": ["in_quantity"],
                "second": ["first"],
                "third": ["second"],
            },
            "feature_groupby_flg": {"first": True, "second": False, "third": False},
            "ext_cols": {"list": []},
        }

        processor.process_group(sample_group_df, cfg_model)

        # Verify execution order
        assert execution_order == ["first", "second", "third"]

    def test_attribute_available_for_subsequent_filter(
        self, processor, sample_group_df
    ):
        """Attribute computed earlier should be available for later filter."""
        cfg_model = {
            "exec_seq": ["group_avg", "deviation_from_avg"],
            "feature_funcs": {
                "group_avg": lambda qty: np.mean(qty),
                "deviation_from_avg": lambda qty, avg: qty - avg,
            },
            "feature_args": {
                "group_avg": ["in_quantity"],
                "deviation_from_avg": ["in_quantity", "group_avg"],
            },
            "feature_groupby_flg": {"group_avg": True, "deviation_from_avg": False},
            "ext_cols": {"list": []},
        }

        result = processor.process_group(sample_group_df, cfg_model)

        # group_avg = (5 + 3 + 2) / 3 = 3.33...
        avg = 10 / 3
        assert abs(result["agg_results"]["group_avg"] - avg) < 0.01

        # deviation = [5-3.33, 3-3.33, 2-3.33] = [1.67, -0.33, -1.33]
        expected = [5 - avg, 3 - avg, 2 - avg]
        actual = result["data_in"]["deviation_from_avg"].tolist()
        for e, a in zip(expected, actual):
            assert abs(e - a) < 0.01


class TestProcessAllGroups:
    """Tests for process_all_groups method."""

    def test_process_multiple_groups(self, processor):
        """Should process each group independently."""
        df = pd.DataFrame(
            {"group_col": ["A", "A", "B", "B", "B"], "in_quantity": [5, 3, 2, 4, 6]}
        )

        cfg_model = {
            "group_by": "group_col",
            "exec_seq": ["sum_qty"],
            "feature_funcs": {"sum_qty": lambda qty: np.sum(qty)},
            "feature_args": {"sum_qty": ["in_quantity"]},
            "feature_groupby_flg": {"sum_qty": True},
            "ext_cols": {"list": []},
        }

        filters_df, attrs_df = processor.process_all_groups(df, cfg_model)

        # Should have 2 groups in attrs_df
        assert len(attrs_df) == 2

        # Group A: sum = 5 + 3 = 8
        # Group B: sum = 2 + 4 + 6 = 12
        group_a = attrs_df[attrs_df["group_col"] == "A"]["sum_qty"].values[0]
        group_b = attrs_df[attrs_df["group_col"] == "B"]["sum_qty"].values[0]
        assert group_a == 8
        assert group_b == 12

    def test_enrichment_mode_no_groupby(self, processor):
        """When group_by is None, should process in enrichment mode (filters only)."""
        df = pd.DataFrame(
            {"in_quantity": [5, 3, 2], "in_price_total": [25000, 15000, 10000]}
        )

        cfg_model = {
            "group_by": None,  # Enrichment mode
            "exec_seq": ["is_high_qty", "is_expensive"],
            "feature_funcs": {
                "is_high_qty": lambda qty: qty > 3,
                "is_expensive": lambda price: price > 12000,
            },
            "feature_args": {
                "is_high_qty": ["in_quantity"],
                "is_expensive": ["in_price_total"],
            },
            "feature_groupby_flg": {"is_high_qty": False, "is_expensive": False},
            "ext_cols": {"list": []},
        }

        filters_df, attrs_df = processor.process_all_groups(df, cfg_model)

        # Enrichment mode: attrs_df should be empty
        assert len(attrs_df) == 0

        # filters_df should have all rows and new columns
        assert len(filters_df) == 3
        assert "is_high_qty" in filters_df.columns
        assert "is_expensive" in filters_df.columns


class TestFeatureTypeDetector:
    """Tests for FeatureTypeDetector used in 4-case logic."""

    def test_detector_identifies_aggregation(self):
        """Detector should identify aggregation keywords."""
        detector = FeatureTypeDetector()

        # Functions with aggregation
        def with_sum(x):
            return np.sum(x)

        def with_mean(x):
            return x.mean()

        def with_max(x):
            return np.nanmax(x)

        # Lambda doesn't have source, but string does
        assert detector.is_aggregation("np.sum(x)")
        assert detector.is_aggregation(".mean()")
        assert detector.is_aggregation("np.nanmax(x)")

    def test_detector_identifies_non_aggregation(self):
        """Detector should not flag non-aggregation functions."""
        detector = FeatureTypeDetector()

        # Functions without aggregation
        assert not detector.is_aggregation("x * 2")
        assert not detector.is_aggregation("x > threshold")
        assert not detector.is_aggregation("x + y")


class TestFeatureCalculator:
    """Tests for FeatureCalculator used in 4-case logic."""

    def test_calculate_filter_vectorized(self):
        """calculate_filter should produce row-level results."""
        calculator = FeatureCalculator()

        args_data = [np.array([1, 2, 3, 4, 5])]
        func = lambda x: x * 2

        result = calculator.calculate_filter("test", func, args_data)

        assert len(result) == 5
        assert list(result) == [2, 4, 6, 8, 10]

    def test_calculate_attribute_scalar(self):
        """calculate_attribute should produce scalar result."""
        calculator = FeatureCalculator()

        args_data = [np.array([1, 2, 3, 4, 5])]
        func = lambda x: np.sum(x)

        result = calculator.calculate_attribute("test", func, args_data)

        assert result == 15

    def test_calculate_filter_with_multiple_args(self):
        """calculate_filter should handle multiple arguments."""
        calculator = FeatureCalculator()

        args_data = [np.array([1, 2, 3]), np.array([10, 20, 30])]
        func = lambda x, y: x + y

        result = calculator.calculate_filter("test", func, args_data)

        assert list(result) == [11, 22, 33]

    def test_calculate_filter_with_scalar_from_agg_results(self):
        """calculate_filter should handle scalar (from agg_results) alongside array."""
        calculator = FeatureCalculator()

        args_data = [
            np.array([10, 20, 30]),  # From data_in
            5,  # Scalar from agg_results
        ]
        func = lambda x, y: x > y

        result = calculator.calculate_filter("test", func, args_data)

        assert list(result) == [True, True, True]

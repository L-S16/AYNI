"""
Tests for ConfigManager - Configuration Management

AC#2: Core Module Unit Tests
- ConfigManager user config handling
- Runtime config per model
- Effective config (merge behavior)

Story: 4.5-2-standalone-engine-test-suite
"""
import pytest
from gabeda.core.config import ConfigManager


class TestConfigManagerInitialization:
    """Tests for ConfigManager initialization."""

    def test_initialization_with_user_config(self):
        """ConfigManager should accept and store user config."""
        user_config = {"models_folder": "models", "default_float": 0.0, "verbose": True}
        cm = ConfigManager(user_config)

        assert cm.get_user_config("models_folder") == "models"
        assert cm.get_user_config("default_float") == 0.0
        assert cm.get_user_config("verbose") is True

    def test_initialization_with_empty_config(self):
        """ConfigManager should handle empty config."""
        cm = ConfigManager({})

        assert cm.get_all_user_config() == {}

    def test_user_config_is_immutable_copy(self):
        """User config should be copied, not referenced."""
        original = {"key": "original"}
        cm = ConfigManager(original)

        # Modify original
        original["key"] = "modified"

        # ConfigManager should still have original
        assert cm.get_user_config("key") == "original"


class TestUserConfigAccess:
    """Tests for user config access methods."""

    @pytest.fixture
    def cm(self):
        """Create ConfigManager with sample config."""
        return ConfigManager(
            {"client": "test_client", "models_folder": "models", "verbose": False}
        )

    def test_get_user_config_existing_key(self, cm):
        """get_user_config should return value for existing key."""
        assert cm.get_user_config("client") == "test_client"
        assert cm.get_user_config("models_folder") == "models"

    def test_get_user_config_missing_key_with_default(self, cm):
        """get_user_config should return default for missing key."""
        result = cm.get_user_config("nonexistent", default="default_value")

        assert result == "default_value"

    def test_get_user_config_missing_key_no_default(self, cm):
        """get_user_config should return None for missing key without default."""
        result = cm.get_user_config("nonexistent")

        assert result is None

    def test_get_all_user_config_returns_copy(self, cm):
        """get_all_user_config should return a copy."""
        all_config = cm.get_all_user_config()

        # Modify the returned config
        all_config["new_key"] = "new_value"

        # Original should be unchanged
        assert cm.get_user_config("new_key") is None


class TestRuntimeConfigManagement:
    """Tests for runtime config per model."""

    @pytest.fixture
    def cm(self):
        """Create ConfigManager with user config."""
        return ConfigManager({"base_key": "base_value"})

    def test_set_runtime_config(self, cm):
        """set_runtime_config should store config for a model."""
        runtime = {"group_by": "product_id", "output_cols": ["total"]}
        cm.set_runtime_config("model1", runtime)

        retrieved = cm.get_runtime_config("model1")

        assert retrieved is not None
        assert retrieved["group_by"] == "product_id"
        assert retrieved["output_cols"] == ["total"]

    def test_get_runtime_config_missing_model(self, cm):
        """get_runtime_config should return None for unknown model."""
        result = cm.get_runtime_config("unknown_model")

        assert result is None

    def test_set_runtime_config_is_copied(self, cm):
        """Runtime config should be copied, not referenced."""
        original = {"key": "original"}
        cm.set_runtime_config("model1", original)

        # Modify original
        original["key"] = "modified"

        # ConfigManager should have original
        assert cm.get_runtime_config("model1")["key"] == "original"

    def test_merge_runtime_config_new_model(self, cm):
        """merge_runtime_config should create config for new model."""
        cm.merge_runtime_config("new_model", {"key1": "value1"})

        result = cm.get_runtime_config("new_model")

        assert result is not None
        assert result["key1"] == "value1"

    def test_merge_runtime_config_existing_model(self, cm):
        """merge_runtime_config should update existing model config."""
        cm.set_runtime_config("model1", {"key1": "value1", "key2": "original"})
        cm.merge_runtime_config("model1", {"key2": "updated", "key3": "new"})

        result = cm.get_runtime_config("model1")

        assert result["key1"] == "value1"  # unchanged
        assert result["key2"] == "updated"  # updated
        assert result["key3"] == "new"  # added


class TestEffectiveConfig:
    """Tests for merged user + runtime config."""

    @pytest.fixture
    def cm(self):
        """Create ConfigManager with user config."""
        return ConfigManager(
            {
                "base_key": "base_value",
                "override_key": "user_value",
                "user_only": "from_user",
            }
        )

    def test_effective_config_without_runtime(self, cm):
        """get_effective_config should return user config if no runtime."""
        effective = cm.get_effective_config("model1")

        assert effective["base_key"] == "base_value"
        assert effective["user_only"] == "from_user"

    def test_effective_config_with_runtime_override(self, cm):
        """Runtime config should override user config."""
        cm.set_runtime_config(
            "model1", {"override_key": "runtime_value", "runtime_only": "from_runtime"}
        )

        effective = cm.get_effective_config("model1")

        assert effective["base_key"] == "base_value"  # from user
        assert effective["override_key"] == "runtime_value"  # runtime wins
        assert effective["user_only"] == "from_user"  # from user
        assert effective["runtime_only"] == "from_runtime"  # from runtime

    def test_effective_config_is_new_dict(self, cm):
        """get_effective_config should return a new dictionary."""
        cm.set_runtime_config("model1", {"key": "value"})

        effective1 = cm.get_effective_config("model1")
        effective2 = cm.get_effective_config("model1")

        # Should be equal but not the same object
        assert effective1 == effective2
        assert effective1 is not effective2


class TestConfigManagerRepr:
    """Tests for string representation."""

    def test_repr_shows_counts(self):
        """__repr__ should show key counts."""
        cm = ConfigManager({"k1": "v1", "k2": "v2"})
        cm.set_runtime_config("model1", {"rk": "rv"})

        repr_str = repr(cm)

        assert "ConfigManager" in repr_str
        assert "user_keys=2" in repr_str
        assert "models=1" in repr_str

"""
Utilities package for GabeDA Analytics.
"""
from __future__ import annotations

from app.lib.gabeda.utils.column_utils import (
    build_column_list,
    deduplicate_columns,
    ensure_columns_exist,
    filter_columns,
    get_column_diff,
    get_columns_by_pattern,
    select_columns_safe,
    validate_column_subset,
)
from app.lib.gabeda.utils.dict_utils import (
    filter_dict_by_keys,
    get_missing_keys,
    get_nested,
    get_or_raise,
    has_all_keys,
    invert_dict,
    merge_dicts,
    normalize_to_list,
    safe_get,
)
from app.lib.gabeda.utils.error_utils import (
    create_error_result,
    error_context,
    handle_data_error,
    handle_file_error,
    safe_execute,
    try_or_default,
    try_or_none,
)
from app.lib.gabeda.utils.file_utils import (
    ensure_directory,
    ensure_path_exists,
    find_matching_dirs,
    get_file_size,
    load_json,
    normalize_path,
    path_exists,
    safe_file_operation,
    save_json,
)
from app.lib.gabeda.utils.log_utils import (
    STATUS_ERROR,
    STATUS_INFO,
    STATUS_SUCCESS,
    STATUS_WARNING,
    log_count_summary,
    log_data_shape,
    log_dependency_chain,
    log_feature_execution,
    log_file_operation,
    log_missing_column,
    log_model_execution,
    log_operation_complete,
    log_operation_start,
    log_progress,
    log_validation_result,
)
from app.lib.gabeda.utils.logger import get_current_level, get_logger, setup_logging
from app.lib.gabeda.utils.validation_utils import (
    validate_all,
    validate_dataframe,
    validate_list_not_empty,
    validate_mutually_exclusive,
    validate_required_keys,
    validate_value_range,
)

__all__ = [
    # Logger utilities
    "setup_logging",
    "get_logger",
    "get_current_level",
    # Dictionary utilities
    "safe_get",
    "normalize_to_list",
    "merge_dicts",
    "get_nested",
    "filter_dict_by_keys",
    "get_or_raise",
    "has_all_keys",
    "get_missing_keys",
    "invert_dict",
    # File utilities
    "ensure_path_exists",
    "ensure_directory",
    "path_exists",
    "find_matching_dirs",
    "save_json",
    "load_json",
    "safe_file_operation",
    "get_file_size",
    "normalize_path",
    # Column utilities
    "select_columns_safe",
    "filter_columns",
    "build_column_list",
    "ensure_columns_exist",
    "deduplicate_columns",
    "get_columns_by_pattern",
    "get_column_diff",
    "validate_column_subset",
    # Log utilities
    "log_operation_start",
    "log_operation_complete",
    "log_validation_result",
    "log_data_shape",
    "log_missing_column",
    "log_dependency_chain",
    "log_feature_execution",
    "log_file_operation",
    "log_count_summary",
    "log_model_execution",
    "log_progress",
    "STATUS_SUCCESS",
    "STATUS_WARNING",
    "STATUS_ERROR",
    "STATUS_INFO",
    # Validation utilities
    "validate_dataframe",
    "validate_required_keys",
    "validate_mutually_exclusive",
    "validate_value_range",
    "validate_list_not_empty",
    "validate_all",
    # Error utilities
    "safe_execute",
    "error_context",
    "create_error_result",
    "handle_file_error",
    "handle_data_error",
    "try_or_none",
    "try_or_default",
]

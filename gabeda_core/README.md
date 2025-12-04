# GabeDA Core

**Analytics calculation engine for feature processing and model execution.**

GabeDA Core is a Python library that provides a powerful 4-case logic system for single-loop execution of features, filters, and attributes in data analytics pipelines.

## Features

- **4-Case Logic Engine**: Intelligent processing of filters and attributes
  - Case 1: Standard filters
  - Case 2: Filters using attributes (key innovation)
  - Case 3: Attribute aggregation
  - Case 4: Attribute composition

- **Single-Loop Execution**: Efficient data processing with minimal overhead
- **Feature Calculation**: Row-level and group-level computations
- **External Data Integration**: Seamless integration with external data sources
- **Excel Export**: Formatted export capabilities with custom styling
- **State Management**: Robust context and configuration handling

## Installation

### From GitHub (Development)

```bash
pip install git+https://github.com/brownbull/gabeda-core.git
```

### From PyPI (when published)

```bash
pip install gabeda-core
```

### For Local Development

```bash
git clone https://github.com/brownbull/gabeda-core.git
cd gabeda-core
pip install -e .
```

## Quick Start

```python
from gabeda.core import GabedaContext, ConfigManager
from gabeda.execution import ExecutionOrchestrator, ModelExecutor

# Initialize configuration
config_manager = ConfigManager(user_config={
    "models": {
        "my_model": {
            "features": [...],
            "groupby": "customer_id"
        }
    }
})

# Create context
context = GabedaContext(config_manager=config_manager)

# Execute pipeline
orchestrator = ExecutionOrchestrator(context)
results = orchestrator.execute_all()
```

## Package Structure

```
gabeda/
├── core/               # State management, configuration, constants
├── execution/          # Calculator, groupby processor, orchestrator
├── export/             # Excel export and formatters
├── features/           # Feature analysis and detection
├── preprocessing/      # Data preprocessing utilities
└── utils/              # Logger and helper functions
```

## Core Modules

### `gabeda.core`
- `GabedaContext`: Central state management
- `ConfigManager`: Configuration handling
- `OperationResult`: Result containers

### `gabeda.execution`
- `ExecutionOrchestrator`: Multi-model pipeline orchestration
- `ModelExecutor`: Single model execution coordinator
- `FeatureCalculator`: Feature calculation engine
- `GroupByProcessor`: Single-loop group processing with 4-case logic

### `gabeda.export`
- `ExcelExporter`: Export results to formatted Excel files
- `ExcelFormatter`: Custom styling and formatting

### `gabeda.features`
- `FeatureAnalyzer`: Feature dependency analysis
- `FeatureDetector`: Automatic feature detection
- `FeatureStore`: Feature metadata storage

## Requirements

- Python >= 3.9
- pandas >= 2.1.0
- numpy >= 1.24.0
- openpyxl >= 3.1.0

## Development

### Install Development Dependencies

```bash
pip install -e ".[dev]"
```

### Run Tests

```bash
pytest tests/
pytest --cov=gabeda tests/
```

### Code Quality

```bash
# Format code
black src/

# Lint
flake8 src/

# Type check
mypy src/
```

## Integration with Django Backend

To use in your Django backend (e.g., `ayni_be`):

1. Add to `requirements.txt`:
   ```
   git+https://github.com/brownbull/gabeda-core.git@main#egg=gabeda-core
   ```

2. Use in your Django views/services:
   ```python
   from gabeda.execution import ExecutionOrchestrator
   from gabeda.core import GabedaContext

   def process_analytics(request):
       context = GabedaContext(config_manager=config_manager)
       orchestrator = ExecutionOrchestrator(context)
       results = orchestrator.execute_all()
       return results
   ```

## Railway Deployment

GabeDA Core works seamlessly with Railway deployments:

1. Railway automatically installs from your `requirements.txt`
2. No special configuration needed
3. Supports both public and private GitHub repositories

For private repos, configure Railway with GitHub access tokens.

## Documentation

Full documentation is available at: [Documentation URL]

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

- **Issues**: [GitHub Issues](https://github.com/brownbull/gabeda-core/issues)
- **Discussions**: [GitHub Discussions](https://github.com/brownbull/gabeda-core/discussions)
- **Email**: carcamo.gabriel@gmail.com

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history.

## Authors

- Gabe C - Initial work

## Acknowledgments

- Built for the AYNI analytics platform
- Inspired by modern feature engineering practices

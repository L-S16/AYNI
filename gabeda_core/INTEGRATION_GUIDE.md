# Integration Guide: gabeda-core with ayni_be

This guide walks you through integrating the `gabeda-core` package into your Django backend (`ayni_be`) for Railway deployment.

---

## Step 1: Create the New Repository

### 1.1 Create GitHub Repository

1. Go to GitHub and create a new repository named `gabeda-core`
2. Make it **private** or **public** (your choice)
3. **DO NOT** initialize with README (we'll push our own)

### 1.2 Prepare Local Directory

```bash
# Create new directory for the package
mkdir C:\Projects\play\gabeda-core
cd C:\Projects\play\gabeda-core

# Initialize git
git init
git branch -M main
```

### 1.3 Copy Source Code

**Option A: Manual Copy**
```bash
# Copy the src/ folder contents
xcopy /E /I C:\Projects\play\ayni_core\src C:\Projects\play\gabeda-core\src\gabeda

# Note: Rename 'src' to 'gabeda' to match package name
```

**Option B: Use robocopy (Windows)**
```bash
robocopy C:\Projects\play\ayni_core\src C:\Projects\play\gabeda-core\src\gabeda /E /XD __pycache__ .pytest_cache
```

### 1.4 Copy Package Files

```bash
# Copy all files from NEW_PACKAGE_FILES/
copy C:\Projects\play\ayni_core\NEW_PACKAGE_FILES\* C:\Projects\play\gabeda-core\
```

### 1.5 Fix Import Statements

**IMPORTANT**: You need to update all imports from `src.` to `gabeda.`

```bash
cd C:\Projects\play\gabeda-core\src\gabeda

# On Windows with PowerShell:
Get-ChildItem -Recurse -Filter *.py | ForEach-Object {
    (Get-Content $_.FullName) -replace 'from src\.', 'from gabeda.' -replace 'import src\.', 'import gabeda.' | Set-Content $_.FullName
}

# OR manually edit each file:
# Change: from src.core import X
# To:     from gabeda.core import X
```

### 1.6 Update Package Metadata

Edit `setup.py` and `pyproject.toml`:
- Replace `yourusername` with your GitHub username
- Update `author` and `author_email`
- Update repository URLs

### 1.7 Create Initial Commit

```bash
cd C:\Projects\play\gabeda-core

git add .
git commit -m "Initial commit: GabeDA Core package"
git remote add origin https://github.com/yourusername/gabeda-core.git
git push -u origin main
```

---

## Step 2: Integrate with ayni_be

### 2.1 Update requirements.txt

Edit `C:\Projects\play\ayni_be\requirements.txt` and add:

```txt
# GabeDA Core - Analytics Engine
git+https://github.com/yourusername/gabeda-core.git@main#egg=gabeda-core
```

**For private repos**, use:
```txt
git+https://${GITHUB_TOKEN}@github.com/yourusername/gabeda-core.git@main#egg=gabeda-core
```

### 2.2 Install Locally

```bash
cd C:\Projects\play\ayni_be

# Activate virtual environment
.\benv\Scripts\activate  # Windows
# or
source benv/bin/activate  # Unix/Mac

# Install the package
pip install git+https://github.com/yourusername/gabeda-core.git@main#egg=gabeda-core

# OR for local development (editable install)
pip install -e ../gabeda-core
```

### 2.3 Test Import

```bash
python manage.py shell
```

```python
# Test imports
from gabeda.core import GabedaContext, ConfigManager
from gabeda.execution import ExecutionOrchestrator, ModelExecutor
from gabeda.export import ExcelExporter

print("✓ gabeda-core imported successfully!")
```

---

## Step 3: Use in Django Backend

### 3.1 Create Service Layer

Create `C:\Projects\play\ayni_be\apps\analytics\services.py`:

```python
"""
Analytics Service - GabeDA Integration
"""
from typing import Dict, Any
from gabeda.core import GabedaContext, ConfigManager
from gabeda.execution import ExecutionOrchestrator
from gabeda.export import ExcelExporter


class AnalyticsService:
    """Service layer for GabeDA analytics processing."""

    def __init__(self, user_config: Dict[str, Any]):
        """Initialize with user configuration."""
        self.config_manager = ConfigManager(user_config=user_config)
        self.context = GabedaContext(config_manager=self.config_manager)

    def execute_models(self, model_names: list[str] = None):
        """Execute analytics models."""
        orchestrator = ExecutionOrchestrator(self.context)

        if model_names:
            results = {}
            for model_name in model_names:
                results[model_name] = orchestrator.execute_model(model_name)
            return results
        else:
            return orchestrator.execute_all()

    def export_to_excel(self, results: Dict, output_path: str):
        """Export results to Excel."""
        exporter = ExcelExporter()
        exporter.export(results, output_path)
        return output_path
```

### 3.2 Create API Endpoint

Update `C:\Projects\play\ayni_be\apps\analytics\views.py`:

```python
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .services import AnalyticsService


class ExecuteAnalyticsView(APIView):
    """Execute GabeDA analytics models."""

    def post(self, request):
        """
        Execute analytics with provided configuration.

        Request body:
        {
            "config": {...},
            "models": ["model1", "model2"]  # optional
        }
        """
        user_config = request.data.get('config')
        model_names = request.data.get('models')

        if not user_config:
            return Response(
                {"error": "Configuration required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            service = AnalyticsService(user_config)
            results = service.execute_models(model_names)

            return Response({
                "success": True,
                "results": results
            })
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
```

### 3.3 Register URLs

Update `C:\Projects\play\ayni_be\apps\analytics\urls.py`:

```python
from django.urls import path
from .views import ExecuteAnalyticsView

urlpatterns = [
    path('execute/', ExecuteAnalyticsView.as_view(), name='execute-analytics'),
]
```

---

## Step 4: Railway Deployment Configuration

### 4.1 Configure Railway for Private Repo (if needed)

If `gabeda-core` is **private**:

1. Go to Railway project settings
2. Navigate to **Variables**
3. Add environment variable:
   - Key: `GITHUB_TOKEN`
   - Value: Your GitHub Personal Access Token with `repo` scope

4. Update `requirements.txt`:
   ```txt
   git+https://${GITHUB_TOKEN}@github.com/yourusername/gabeda-core.git@main#egg=gabeda-core
   ```

### 4.2 Verify Railway Build

Railway will automatically:
1. Read `requirements.txt`
2. Install `gabeda-core` from GitHub
3. Build and deploy your Django app

Monitor the build logs to ensure successful installation.

### 4.3 Railway Build Command (if needed)

If Railway needs explicit instructions, add to `railway.toml`:

```toml
[build]
builder = "nixpacks"

[deploy]
startCommand = "python manage.py migrate && gunicorn config.wsgi:application"
```

---

## Step 5: Development Workflow

### 5.1 Local Development

For active development on both repos:

```bash
# Install gabeda-core in editable mode
cd C:\Projects\play\ayni_be
pip install -e ../gabeda-core
```

Changes to `gabeda-core` are immediately reflected in `ayni_be`.

### 5.2 Updating gabeda-core

When you make changes to `gabeda-core`:

```bash
cd C:\Projects\play\gabeda-core
git add .
git commit -m "Update feature X"
git push origin main
```

Then in `ayni_be`:

```bash
# Reinstall to get latest changes
pip install --upgrade --force-reinstall git+https://github.com/yourusername/gabeda-core.git@main#egg=gabeda-core
```

### 5.3 Version Pinning (Recommended for Production)

Instead of `@main`, use version tags:

```txt
# requirements.txt
git+https://github.com/yourusername/gabeda-core.git@v0.1.0#egg=gabeda-core
```

Create tags in `gabeda-core`:
```bash
git tag -a v0.1.0 -m "Release version 0.1.0"
git push origin v0.1.0
```

---

## Step 6: Testing

### 6.1 Create Tests

`C:\Projects\play\ayni_be\tests\test_analytics_integration.py`:

```python
import pytest
from apps.analytics.services import AnalyticsService


@pytest.mark.django_db
def test_gabeda_integration():
    """Test GabeDA core integration."""
    config = {
        "models": {
            "test_model": {
                "features": [],
                "groupby": "id"
            }
        }
    }

    service = AnalyticsService(user_config=config)
    assert service.context is not None
    assert service.config_manager is not None


def test_import_gabeda_modules():
    """Test that all gabeda modules can be imported."""
    from gabeda.core import GabedaContext, ConfigManager
    from gabeda.execution import ExecutionOrchestrator
    from gabeda.export import ExcelExporter

    assert GabedaContext is not None
    assert ConfigManager is not None
    assert ExecutionOrchestrator is not None
    assert ExcelExporter is not None
```

### 6.2 Run Tests

```bash
cd C:\Projects\play\ayni_be
pytest tests/test_analytics_integration.py -v
```

---

## Troubleshooting

### Issue: Import errors after installation

**Solution**: Ensure all imports were updated from `src.` to `gabeda.`

```bash
# Check for remaining 'src' imports
cd C:\Projects\play\gabeda-core
grep -r "from src\." src/
grep -r "import src\." src/
```

### Issue: Railway build fails with authentication error

**Solution**:
1. Verify `GITHUB_TOKEN` is set in Railway variables
2. Ensure token has `repo` scope
3. Check requirements.txt uses `${GITHUB_TOKEN}` syntax

### Issue: Package not found after installation

**Solution**:
```bash
# Verify installation
pip list | grep gabeda

# Reinstall
pip uninstall gabeda-core
pip install git+https://github.com/yourusername/gabeda-core.git@main#egg=gabeda-core
```

### Issue: Module import errors in Django

**Solution**: Check `PYTHONPATH` and ensure package is installed in correct virtual environment:
```bash
python -c "import gabeda; print(gabeda.__file__)"
```

---

## Summary Checklist

- [ ] Created `gabeda-core` repository on GitHub
- [ ] Copied `src/` code to `gabeda-core/src/gabeda/`
- [ ] Updated all imports from `src.` to `gabeda.`
- [ ] Copied package files (setup.py, README.md, etc.)
- [ ] Updated package metadata (author, URLs)
- [ ] Committed and pushed to GitHub
- [ ] Added `gabeda-core` to `ayni_be/requirements.txt`
- [ ] Tested local installation and imports
- [ ] Created Django service layer for GabeDA
- [ ] Created API endpoints
- [ ] Configured Railway environment variables (if private repo)
- [ ] Verified Railway deployment
- [ ] Created integration tests

---

## Next Steps

1. **Versioning**: Start using semantic versioning with git tags
2. **CI/CD**: Add GitHub Actions for automated testing
3. **Documentation**: Expand README with usage examples
4. **PyPI**: Consider publishing to PyPI for easier installation
5. **Type Hints**: Add `py.typed` file for type checking support

---

**Questions or Issues?**
- Check [gabeda-core issues](https://github.com/yourusername/gabeda-core/issues)
- Review Railway build logs
- Test locally first with `pip install -e ../gabeda-core`

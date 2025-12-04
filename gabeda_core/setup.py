"""
GabeDA Core - Setup Configuration
Analytics calculation engine for feature processing and model execution.
"""

from pathlib import Path

from setuptools import find_packages, setup

# Read README for long description
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding="utf-8")

setup(
    name="gabeda-core",
    version="0.1.0",
    author="Gabe C",
    author_email="carcamo.gabriel@gmail.com",
    description="GabeDA Analytics calculation engine for feature processing and model execution",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/brownbull/gabeda-core",
    project_urls={
        "Bug Tracker": "https://github.com/brownbull/gabeda-core/issues",
        "Documentation": "https://github.com/brownbull/gabeda-core#readme",
        "Source Code": "https://github.com/brownbull/gabeda-core",
    },
    # Package discovery
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    # Python version requirement
    python_requires=">=3.9",
    # Dependencies (extracted from your src/ imports)
    install_requires=[
        "pandas>=2.1.0",
        "numpy>=1.24.0",
        "openpyxl>=3.1.0",  # For Excel export
        "typing-extensions>=4.5.0",  # For type hints
    ],
    # Optional dependencies for development
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
        "docs": [
            "sphinx>=7.0.0",
            "sphinx-rtd-theme>=1.3.0",
        ],
    },
    # Package classifiers
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Information Analysis",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    # Keywords for PyPI search
    keywords="analytics, feature-engineering, data-processing, calculation-engine",
    # Include package data (if you have config files, etc.)
    include_package_data=True,
    # Entry points (if you want CLI commands)
    # entry_points={
    #     "console_scripts": [
    #         "gabeda=gabeda.cli:main",
    #     ],
    # },
    # Zip safe
    zip_safe=False,
)

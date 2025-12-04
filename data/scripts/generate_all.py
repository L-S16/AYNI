#!/usr/bin/env python3
"""
Master Script - Generate All POS Sample Data (Retail Sales Focus)

Runs all individual POS generators to create sample CSV files
for testing the Chilean POS detection system.

All samples are RETAIL SALES TRANSACTIONS (not payroll/HR/accounting).

Supported POS Systems:
- Defontana: Chilean ERP with POS module
- Softland: Popular Chilean retail POS (replaces Buk which is HR)
- Nubox: Electronic invoicing for retail
- Siigo: Cloud-based retail POS
- Generic Chilean: Chilean number format (1.234,56)

Usage:
    python generate_all.py [--small] [--medium] [--large] [--all]
    python generate_all.py --rows 100  # Custom row count
"""

import argparse
import shutil
import sys
from pathlib import Path

# Import all generators
from generate_defontana import generate_defontana_samples
from generate_softland import generate_softland_samples  # Replaced Buk
from generate_nubox import generate_nubox_samples
from generate_siigo import generate_siigo_samples
from generate_generic_chilean import generate_generic_chilean_samples


def clean_data_folders(data_dir: Path) -> None:
    """Remove existing POS data folders"""
    folders = ["defontana", "softland", "buk", "nubox", "siigo", "generic_chilean"]

    for folder in folders:
        folder_path = data_dir / folder
        if folder_path.exists():
            shutil.rmtree(folder_path)
            print(f"🗑️  Removed {folder_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate sample CSV files for Chilean POS systems (retail sales focus)"
    )
    parser.add_argument(
        "--small", action="store_true", help="Generate only small samples (50 rows)"
    )
    parser.add_argument(
        "--medium",
        action="store_true",
        help="Generate small + medium samples (50 + 500 rows)",
    )
    parser.add_argument(
        "--large", action="store_true", help="Generate all sizes (50 + 500 + 2000 rows)"
    )
    parser.add_argument("--all", action="store_true", help="Same as --large")
    parser.add_argument(
        "--rows",
        type=int,
        default=None,
        help="Custom number of rows (single file per system)",
    )
    parser.add_argument(
        "--clean", action="store_true", help="Remove existing data before generating"
    )

    args = parser.parse_args()

    data_dir = Path(__file__).parent.parent

    print("=" * 65)
    print("🇨🇱 Chilean POS Sample Data Generator - RETAIL SALES FOCUS")
    print("=" * 65)
    print(f"\nOutput directory: {data_dir}")

    if args.clean:
        print("\n🧹 Cleaning existing data...")
        clean_data_folders(data_dir)

    # Determine row counts
    if args.rows:
        num_small = args.rows
        num_medium = 0
        num_large = 0
        print(f"\n📊 Generating {args.rows} rows per system...")
    elif args.small:
        num_small = 50
        num_medium = 0
        num_large = 0
        print("\n📊 Generating small samples (50 rows each)...")
    elif args.medium:
        num_small = 50
        num_medium = 500
        num_large = 0
        print("\n📊 Generating small + medium samples...")
    else:
        num_small = 50
        num_medium = 500
        num_large = 2000
        print("\n📊 Generating all sample sizes...")

    # Generate samples for each POS system
    generators = [
        ("Defontana (ERP/POS)", generate_defontana_samples, data_dir / "defontana"),
        ("Softland (Retail POS)", generate_softland_samples, data_dir / "softland"),
        ("Nubox (Invoicing)", generate_nubox_samples, data_dir / "nubox"),
        ("Siigo (Cloud POS)", generate_siigo_samples, data_dir / "siigo"),
        (
            "Generic Chilean",
            generate_generic_chilean_samples,
            data_dir / "generic_chilean",
        ),
    ]

    for name, generator_func, output_dir in generators:
        try:
            generator_func(
                output_dir,
                num_small=num_small,
                num_medium=num_medium,
                num_large=num_large,
            )
        except Exception as e:
            print(f"❌ Error generating {name} samples: {e}")
            import traceback

            traceback.print_exc()
            sys.exit(1)

    # Summary
    print("\n" + "=" * 65)
    print("✅ All sample files generated successfully!")
    print("=" * 65)

    # List generated files
    print("\n📁 Generated files (all retail sales transactions):")
    for folder in ["defontana", "softland", "nubox", "siigo", "generic_chilean"]:
        folder_path = data_dir / folder
        if folder_path.exists():
            files = list(folder_path.glob("*.csv"))
            print(f"\n  {folder}/")
            for f in sorted(files):
                size_kb = f.stat().st_size / 1024
                print(f"    └─ {f.name} ({size_kb:.1f} KB)")

    print("\n🎯 Upload these files to test POS detection badges.")
    print("   Each file contains realistic Chilean retail sales data.")


if __name__ == "__main__":
    main()

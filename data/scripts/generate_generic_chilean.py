#!/usr/bin/env python3
"""
Generic Chilean Format Sample Data Generator

Generates CSV files with Chilean number format (1.234,56) but without
specific POS system keywords. This triggers the generic_chilean detection
based on number format analysis rather than column name matching.

Used to test the fallback detection when a file uses Chilean formatting
but doesn't match any known POS system patterns.
"""

import random
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from base_generator import (
    generate_product,
    generate_customer_name,
    generate_transactions,
    format_chilean_number,
    save_csv,
)

# Generic column names that don't match any specific POS pattern
# but the data uses Chilean number format


def generate_generic_chilean_row(date: datetime) -> dict:
    """Generate a generic Chilean-format transaction row"""
    category, product, unit_price = generate_product()
    quantity = random.randint(1, 10)

    subtotal = unit_price * quantity
    tax = subtotal * 0.19
    total = subtotal + tax

    # Use generic column names (not POS-specific)
    return {
        "Date": date.strftime("%d-%m-%Y"),
        "Time": f"{random.randint(8, 21):02d}:{random.randint(0, 59):02d}",
        "Invoice": f"INV-{random.randint(10000, 99999)}",
        "Customer": generate_customer_name(),
        "Product": product,
        "Category": category,
        "Qty": str(quantity),
        # Chilean format numbers (1.234,56) - this triggers detection
        "Unit Price": format_chilean_number(unit_price, use_chilean_format=True),
        "Subtotal": format_chilean_number(subtotal, use_chilean_format=True),
        "Tax": format_chilean_number(tax, use_chilean_format=True),
        "Total": format_chilean_number(total, use_chilean_format=True),
        "Payment": random.choice(["Cash", "Card", "Transfer"]),
        "Status": "Completed",
    }


def generate_generic_us_row(date: datetime) -> dict:
    """Generate a US-format transaction row (for comparison)"""
    category, product, unit_price = generate_product()
    quantity = random.randint(1, 10)

    subtotal = unit_price * quantity
    tax = subtotal * 0.19
    total = subtotal + tax

    return {
        "Date": date.strftime("%m/%d/%Y"),  # US date format
        "Time": f"{random.randint(8, 21):02d}:{random.randint(0, 59):02d}",
        "Invoice": f"INV-{random.randint(10000, 99999)}",
        "Customer": generate_customer_name(),
        "Product": product,
        "Category": category,
        "Qty": str(quantity),
        # US format numbers (1,234.56)
        "Unit Price": format_chilean_number(unit_price, use_chilean_format=False),
        "Subtotal": format_chilean_number(subtotal, use_chilean_format=False),
        "Tax": format_chilean_number(tax, use_chilean_format=False),
        "Total": format_chilean_number(total, use_chilean_format=False),
        "Payment": random.choice(["Cash", "Card", "Transfer"]),
        "Status": "Completed",
    }


def generate_generic_chilean_samples(
    output_dir: Path,
    num_small: int = 50,
    num_medium: int = 500,
    num_large: int = 2000,
) -> None:
    """Generate generic Chilean format sample CSV files"""

    headers = [
        "Date",
        "Time",
        "Invoice",
        "Customer",
        "Product",
        "Category",
        "Qty",
        "Unit Price",
        "Subtotal",
        "Tax",
        "Total",
        "Payment",
        "Status",
    ]

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 11, 30)

    print("\n📊 Generating Generic Chilean format samples...")

    # Chilean format samples (should be detected as generic_chilean)
    small_rows = generate_transactions(
        num_small, start_date, end_date, generate_generic_chilean_row
    )
    save_csv(output_dir / "generic_chilean_small.csv", headers, small_rows)

    medium_rows = generate_transactions(
        num_medium, start_date, end_date, generate_generic_chilean_row
    )
    save_csv(output_dir / "generic_chilean_medium.csv", headers, medium_rows)

    large_rows = generate_transactions(
        num_large, start_date, end_date, generate_generic_chilean_row
    )
    save_csv(output_dir / "generic_chilean_large.csv", headers, large_rows)

    # Also generate US format samples (should NOT be detected as Chilean)
    print("\n📊 Generating US format samples (for comparison)...")

    us_small_rows = generate_transactions(
        num_small, start_date, end_date, generate_generic_us_row
    )
    save_csv(output_dir / "us_format_small.csv", headers, us_small_rows)


if __name__ == "__main__":
    output_dir = Path(__file__).parent.parent / "generic_chilean"
    generate_generic_chilean_samples(output_dir)
    print("\n✅ Generic Chilean sample generation complete!")

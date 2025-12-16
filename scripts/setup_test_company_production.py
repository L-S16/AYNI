#!/usr/bin/env python3
"""
Script to update test company data to 2025 and add second location.

Run with: DATABASE_URL="your-connection-string" python scripts/setup_test_company_production.py
"""
import os
import sys

# Require DATABASE_URL from environment - never hardcode credentials
if "DATABASE_URL" not in os.environ:
    print("ERROR: DATABASE_URL environment variable is required")
    print(
        "Usage: DATABASE_URL='postgresql+psycopg://...' python scripts/setup_test_company_production.py"
    )
    sys.exit(1)

# ruff: noqa: E402
from datetime import date
from decimal import Decimal
import uuid

from sqlalchemy import create_engine, text

engine = create_engine(os.environ["DATABASE_URL"])

company_id = 9
existing_location_id = 12  # Casa Matriz

with engine.begin() as conn:
    # 1. Add a second location
    result = conn.execute(
        text(
            """
        INSERT INTO locations (company_id, name, address, created_at)
        VALUES (:company_id, :name, :address, NOW())
        RETURNING id
    """
        ),
        {
            "company_id": company_id,
            "name": "Sucursal Norte",
            "address": "Av. Norte 456",
        },
    )
    new_location_id = result.fetchone()[0]
    print(f"Created location 'Sucursal Norte' with id={new_location_id}")

    # 2. Update existing transactions to 2025 dates
    conn.execute(
        text(
            """
        UPDATE transaction
        SET transaction_dt = transaction_dt + INTERVAL '1 year'
        WHERE company_id = :company_id
    """
        ),
        {"company_id": company_id},
    )
    print("Updated existing transactions to 2025 dates")

    # 3. Update daily aggregates to 2025
    conn.execute(
        text(
            """
        UPDATE aggregates_daily
        SET period_start = period_start + INTERVAL '1 year',
            period_end = period_end + INTERVAL '1 year'
        WHERE company_id = :company_id
    """
        ),
        {"company_id": company_id},
    )
    print("Updated daily aggregates to 2025 dates")

    # 4. Update monthly aggregates to 2025
    conn.execute(
        text(
            """
        UPDATE aggregates_monthly
        SET period_start = period_start + INTERVAL '1 year',
            period_end = period_end + INTERVAL '1 year'
        WHERE company_id = :company_id
    """
        ),
        {"company_id": company_id},
    )
    print("Updated monthly aggregates to 2025 dates")

    # 5. Add transactions for the new location (Sucursal Norte) - Nov & Dec 2025
    for i in range(200):
        day = (i % 28) + 1
        month = 11 if i < 100 else 12
        tx_date = date(2025, month, day)

        conn.execute(
            text(
                """
            INSERT INTO transaction (
                id, company_id, location_id, transaction_dt,
                product_name, quantity, unit_price, total_amount, created_at
            ) VALUES (
                :id, :company_id, :location_id, :tx_date,
                :product_name, :quantity, :unit_price, :total_amount, NOW()
            )
        """
            ),
            {
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "location_id": new_location_id,
                "tx_date": tx_date,
                "product_name": f"Producto {(i % 10) + 1}",
                "quantity": (i % 5) + 1,
                "unit_price": Decimal("1000") + Decimal(i % 20) * 100,
                "total_amount": (Decimal("1000") + Decimal(i % 20) * 100)
                * ((i % 5) + 1),
            },
        )
    print(f"Added 200 transactions for Sucursal Norte (location {new_location_id})")

    # 6. Add daily aggregates for new location - Nov & Dec 2025
    for month in [11, 12]:
        days_in_month = 30 if month == 11 else 9  # Up to Dec 9
        for day in range(1, days_in_month + 1):
            period_date = date(2025, month, day)
            conn.execute(
                text(
                    """
                INSERT INTO aggregates_daily (
                    company_id, location_id, period_start, period_end,
                    revenue_sum, quantity_sum, transaction_count, created_at
                ) VALUES (
                    :company_id, :location_id, :period_start, :period_end,
                    :revenue_sum, :quantity_sum, :transaction_count, NOW()
                )
            """
                ),
                {
                    "company_id": company_id,
                    "location_id": new_location_id,
                    "period_start": period_date,
                    "period_end": period_date,
                    "revenue_sum": Decimal("15000") + Decimal(day * 500),
                    "quantity_sum": 20 + day,
                    "transaction_count": 5 + (day % 3),
                },
            )
    print("Added daily aggregates for Sucursal Norte")

    # 7. Add monthly aggregates for new location
    for month in [11, 12]:
        month_start = date(2025, month, 1)
        month_end = date(2025, month, 30) if month == 11 else date(2025, month, 9)
        conn.execute(
            text(
                """
            INSERT INTO aggregates_monthly (
                company_id, location_id, period_start, period_end,
                revenue_sum, quantity_sum, transaction_count, created_at
            ) VALUES (
                :company_id, :location_id, :period_start, :period_end,
                :revenue_sum, :quantity_sum, :transaction_count, NOW()
            )
        """
            ),
            {
                "company_id": company_id,
                "location_id": new_location_id,
                "period_start": month_start,
                "period_end": month_end,
                "revenue_sum": Decimal("450000") if month == 11 else Decimal("150000"),
                "quantity_sum": 600 if month == 11 else 200,
                "transaction_count": 100 if month == 11 else 35,
            },
        )
    print("Added monthly aggregates for Sucursal Norte")

print("\nData updated successfully!")
print("- Existing data moved to 2025")
print("- Added second location 'Sucursal Norte'")
print("- Added transactions and aggregates for new location")

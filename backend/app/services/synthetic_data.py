"""
Synthetic transaction data generator for demo companies (Story 3.2)

Generates industry-specific realistic transaction patterns for demo playground.
"""

import random
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Transaction

# Industry-specific patterns from story requirements
INDUSTRY_PATTERNS = {
    "Restaurant": {
        "business_hours": (7, 23),  # 7am-11pm
        "peak_hours": [(12, 14), (19, 21)],  # Lunch & Dinner
        "weekend_multiplier": 1.3,
        "price_range_clp": (5000, 50000),  # $5k-$50k CLP
        "avg_margin_pct": 0.65,  # 35% margin
        "products": [f"FOOD-{i:03d}" for i in range(1, 51)],
        "categories": [
            "Entrada",
            "Plato Principal",
            "Postre",
            "Bebida",
            "Menu del Dia",
        ],
    },
    "Distributor": {
        "business_hours": (9, 18),  # 9am-6pm
        "peak_hours": [(10, 12)],  # Morning
        "weekend_multiplier": 0,  # No weekends
        "price_range_clp": (50000, 500000),  # Bulk orders
        "avg_margin_pct": 0.80,  # 20% margin
        "products": [f"DIST-{i:03d}" for i in range(1, 31)],
        "categories": ["Abarrotes", "Lacteos", "Carnes", "Verduras", "Bebidas"],
    },
    "Clothing": {
        "business_hours": (10, 20),  # 10am-8pm
        "peak_hours": [(18, 20)],  # Evening
        "weekend_multiplier": 1.5,
        "price_range_clp": (10000, 100000),
        "avg_margin_pct": 0.50,  # 50% margin (retail)
        "products": [f"CLOTH-{i:03d}" for i in range(1, 41)],
        "categories": ["Camisas", "Pantalones", "Vestidos", "Zapatos", "Accesorios"],
    },
    "Electronics": {
        "business_hours": (10, 20),
        "peak_hours": [(16, 19)],
        "weekend_multiplier": 1.2,
        "price_range_clp": (50000, 1000000),  # High ticket
        "avg_margin_pct": 0.70,  # 30% margin
        "products": [f"ELEC-{i:03d}" for i in range(1, 31)],
        "categories": ["Telefonia", "Computacion", "Audio", "Video", "Accesorios"],
    },
    "Medical": {
        "business_hours": (8, 19),  # 8am-7pm
        "peak_hours": [(9, 11), (15, 17)],
        "weekend_multiplier": 0.5,  # Half capacity weekends
        "price_range_clp": (3000, 200000),
        "avg_margin_pct": 0.60,  # 40% margin
        "products": [f"MED-{i:03d}" for i in range(1, 61)],
        "categories": [
            "Medicamentos",
            "Cuidado Personal",
            "Vitaminas",
            "Primeros Auxilios",
            "Ortopedia",
        ],
    },
}

# Chilean holidays with higher sales
CHILEAN_HOLIDAYS = [
    (9, 18),  # Fiestas Patrias (Sep 18-19)
    (9, 19),
    (12, 25),  # Christmas
    (1, 1),  # New Year
]


def is_chilean_holiday(date: datetime) -> bool:
    """Check if date is a Chilean holiday."""
    return (date.month, date.day) in CHILEAN_HOLIDAYS


def is_weekend(date: datetime) -> bool:
    """Check if date is weekend (Saturday=5, Sunday=6)."""
    return date.weekday() >= 5


def should_generate_transaction(hour: int, date: datetime, pattern: dict) -> bool:
    """Determine if transaction should be generated for this hour."""
    business_start, business_end = pattern["business_hours"]

    # Outside business hours
    if hour < business_start or hour >= business_end:
        return False

    # Weekend check
    if is_weekend(date):
        if pattern["weekend_multiplier"] == 0:
            return False  # No weekends for distributors
        # Higher chance on weekends for retail
        return random.random() < 0.6 * pattern["weekend_multiplier"]

    # Holiday boost
    if is_chilean_holiday(date):
        return random.random() < 0.8

    # Peak hours boost
    for peak_start, peak_end in pattern["peak_hours"]:
        if peak_start <= hour < peak_end:
            return random.random() < 0.9  # 90% chance during peak

    # Normal hours
    return random.random() < 0.4  # 40% chance during normal hours


def generate_transaction_data(
    location_id: int,
    transaction_datetime: datetime,
    pattern: dict,
    sequence: int,
) -> dict[str, Any]:
    """Generate a single transaction with realistic values."""
    # Random product and category
    product_id = random.choice(pattern["products"])
    category = random.choice(pattern["categories"])

    # Realistic quantity based on industry
    if pattern["avg_margin_pct"] == 0.80:  # Distributor
        quantity = random.randint(10, 100)
    else:
        quantity = random.randint(1, 5)

    # Realistic pricing in CLP
    min_price, max_price = pattern["price_range_clp"]
    price_total = round(random.uniform(min_price, max_price), 2)

    # Calculate cost based on margin
    cost_total = round(price_total * pattern["avg_margin_pct"], 2)
    margin = price_total - cost_total

    # Transaction ID
    transaction_id = f"DEMO-{location_id}-{sequence:06d}"

    # Optional customer ID (60% of transactions)
    customer_id = (
        f"CUST-{random.randint(1, 1000):04d}" if random.random() < 0.6 else None
    )

    return {
        "location_id": location_id,
        "transaction_dt": transaction_datetime,  # Match Transaction model field name
        "transaction_id": transaction_id,
        "product_id": product_id,
        "quantity": quantity,
        "price_total": price_total,
        "cost_total": cost_total,
        "margin": margin,
        "customer_id": customer_id,
        "category": category,
    }


async def generate_synthetic_transactions(
    session: AsyncSession,
    company_id: int,
    location_ids: list[int],
    industry: str,
    months: int = 12,
    target_count: int = 10000,
) -> int:
    """
    Generate synthetic transactions for demo company.

    Args:
        session: Database session
        company_id: Company ID
        location_ids: List of 3 location IDs [primary, sucursal1, sucursal2]
        industry: Industry type
        months: Number of months to generate (default 12)
        target_count: Target number of transactions (default 10,000)

    Returns:
        int: Number of transactions generated

    AC#4: Generate 10,000 transactions with industry-specific patterns
    """
    pattern = INDUSTRY_PATTERNS.get(industry)
    if not pattern:
        raise ValueError(f"Unknown industry: {industry}")

    # Location distribution: 60% / 25% / 15%
    location_weights = [0.60, 0.25, 0.15]

    # Calculate transactions per location
    transactions_per_location = [
        int(target_count * weight) for weight in location_weights
    ]

    # Adjust to hit exact target
    transactions_per_location[0] += target_count - sum(transactions_per_location)

    # Generate date range (last 12 months)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30 * months)

    all_transactions = []
    sequence = 1

    for location_id, transaction_count in zip(
        location_ids, transactions_per_location, strict=False
    ):
        for _ in range(transaction_count):
            # Random date in range
            random_days = random.randint(0, (end_date - start_date).days)
            transaction_date = start_date + timedelta(days=random_days)

            # Random hour (will be filtered by business hours)
            hour = random.randint(0, 23)

            # Check if transaction should be generated at this hour
            if not should_generate_transaction(hour, transaction_date, pattern):
                continue

            # Set specific time
            transaction_datetime = transaction_date.replace(
                hour=hour,
                minute=random.randint(0, 59),
                second=random.randint(0, 59),
            )

            # Generate transaction data
            tx_data = generate_transaction_data(
                location_id=location_id,
                transaction_datetime=transaction_datetime,
                pattern=pattern,
                sequence=sequence,
            )

            # Create Transaction model instance
            transaction = Transaction(company_id=company_id, **tx_data)
            all_transactions.append(transaction)
            sequence += 1

    # Batch insert (1000 rows at a time for performance)
    batch_size = 1000
    for i in range(0, len(all_transactions), batch_size):
        batch = all_transactions[i : i + batch_size]
        session.add_all(batch)
        await session.flush()

    # CRITICAL: Do NOT commit here - let the caller manage transaction boundaries
    # The demo_company service handles the single commit point for atomicity

    return len(all_transactions)

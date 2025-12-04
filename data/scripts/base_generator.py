"""
Base Synthetic Data Generator Module

Provides common utilities for generating realistic Chilean retail transaction data.
Used by all POS-specific generators.
"""

import random
from datetime import datetime, timedelta
from typing import Callable

# Chilean product categories and names
PRODUCT_CATEGORIES = {
    "Alimentos": [
        "Pan Marraqueta",
        "Leche Entera 1L",
        "Arroz Grado 1",
        "Aceite Vegetal",
        "Azúcar Blanca",
        "Café Instantáneo",
        "Té Negro",
        "Galletas Surtidas",
        "Fideos Spaghetti",
        "Salsa de Tomate",
        "Atún en Agua",
        "Legumbres Mix",
        "Harina Sin Polvos",
        "Mermelada Frutilla",
        "Mantequilla 250g",
    ],
    "Bebidas": [
        "Coca-Cola 1.5L",
        "Agua Mineral 1L",
        "Jugo Naranja 1L",
        "Cerveza Lager",
        "Vino Tinto Reserva",
        "Pisco Especial",
        "Bebida Energética",
        "Néctar Durazno",
    ],
    "Limpieza": [
        "Detergente Líquido",
        "Lavalozas 750ml",
        "Cloro 1L",
        "Desinfectante",
        "Papel Higiénico x4",
        "Toallas de Papel",
        "Bolsas de Basura",
        "Esponjas Pack",
    ],
    "Cuidado Personal": [
        "Shampoo 400ml",
        "Jabón Líquido",
        "Pasta Dental",
        "Desodorante",
        "Crema Corporal",
        "Toallas Húmedas",
        "Pañales Talla M",
    ],
    "Lácteos": [
        "Yogurt Natural",
        "Queso Gauda",
        "Mantequilla",
        "Crema 200ml",
        "Leche Descremada",
        "Quesillo 500g",
        "Yogurt Griego",
    ],
}

# Chilean first names
FIRST_NAMES = [
    "María",
    "José",
    "Juan",
    "Ana",
    "Pedro",
    "Carmen",
    "Luis",
    "Rosa",
    "Carlos",
    "Patricia",
    "Miguel",
    "Claudia",
    "Jorge",
    "Sandra",
    "Ricardo",
    "Valentina",
    "Sebastián",
    "Francisca",
    "Martín",
    "Catalina",
    "Diego",
    "Javiera",
    "Felipe",
    "Constanza",
    "Andrés",
    "Macarena",
    "Pablo",
    "Daniela",
]

# Chilean last names
LAST_NAMES = [
    "González",
    "Muñoz",
    "Rojas",
    "Díaz",
    "Pérez",
    "Soto",
    "Contreras",
    "Silva",
    "Martínez",
    "Sepúlveda",
    "Morales",
    "Rodríguez",
    "López",
    "Fuentes",
    "Hernández",
    "García",
    "Garrido",
    "Bravo",
    "Reyes",
    "Núñez",
    "Jara",
    "Vera",
    "Torres",
    "Araya",
    "Espinoza",
    "Valenzuela",
    "Tapia",
]

# Chilean communes (neighborhoods)
COMMUNES = [
    "Providencia",
    "Las Condes",
    "Ñuñoa",
    "Santiago Centro",
    "Vitacura",
    "La Florida",
    "Maipú",
    "Puente Alto",
    "San Bernardo",
    "Peñalolén",
    "Lo Barnechea",
    "Recoleta",
    "Independencia",
    "Estación Central",
]


def generate_rut() -> str:
    """Generate a valid Chilean RUT (XX.XXX.XXX-X format)"""
    # Generate 8-digit body
    body = random.randint(10000000, 99999999)
    body_str = str(body)

    # Calculate verification digit
    reversed_digits = [int(d) for d in reversed(body_str)]
    factors = [2, 3, 4, 5, 6, 7] * 2
    total = sum(d * f for d, f in zip(reversed_digits, factors))
    remainder = 11 - (total % 11)

    if remainder == 11:
        dv = "0"
    elif remainder == 10:
        dv = "K"
    else:
        dv = str(remainder)

    # Format with dots and dash
    formatted = f"{body_str[:2]}.{body_str[2:5]}.{body_str[5:]}-{dv}"
    return formatted


def generate_chilean_date(start_date: datetime, end_date: datetime) -> datetime:
    """Generate a random date between start and end"""
    delta = end_date - start_date
    random_days = random.randint(0, delta.days)
    return start_date + timedelta(days=random_days)


def format_chilean_number(value: float, use_chilean_format: bool = True) -> str:
    """
    Format number in Chilean style (1.234,56) or US style (1,234.56)
    """
    if use_chilean_format:
        # Chilean: period for thousands, comma for decimal
        integer_part = int(value)
        decimal_part = int(round((value - integer_part) * 100))

        # Format integer with dots as thousand separators
        int_str = f"{integer_part:,}".replace(",", ".")
        return f"{int_str},{decimal_part:02d}"
    else:
        # US format
        return f"{value:,.2f}"


def generate_product() -> tuple[str, str, float]:
    """Generate a random product with category, name, and base price"""
    category = random.choice(list(PRODUCT_CATEGORIES.keys()))
    product = random.choice(PRODUCT_CATEGORIES[category])

    # Generate realistic price based on category
    price_ranges = {
        "Alimentos": (500, 5000),
        "Bebidas": (800, 8000),
        "Limpieza": (1000, 6000),
        "Cuidado Personal": (1500, 12000),
        "Lácteos": (600, 4000),
    }
    min_price, max_price = price_ranges[category]
    price = random.randint(min_price, max_price)

    return category, product, float(price)


def generate_customer_name() -> str:
    """Generate a random Chilean name"""
    first = random.choice(FIRST_NAMES)
    last1 = random.choice(LAST_NAMES)
    last2 = random.choice(LAST_NAMES)
    return f"{first} {last1} {last2}"


def generate_folio() -> str:
    """Generate a document folio number"""
    return f"{random.randint(1, 999999):06d}"


def generate_transactions(
    num_rows: int,
    start_date: datetime,
    end_date: datetime,
    row_generator: Callable[[datetime], dict],
) -> list[dict]:
    """
    Generate a list of transaction rows using a custom row generator.

    Args:
        num_rows: Number of transactions to generate
        start_date: Start date for transactions
        end_date: End date for transactions
        row_generator: Function that takes a date and returns a row dict

    Returns:
        List of transaction dictionaries
    """
    transactions = []

    for _ in range(num_rows):
        date = generate_chilean_date(start_date, end_date)
        row = row_generator(date)
        transactions.append(row)

    # Sort by date
    transactions.sort(key=lambda x: list(x.values())[0])

    return transactions


def save_csv(
    filepath: str, headers: list[str], rows: list[dict], encoding: str = "utf-8"
) -> None:
    """Save transactions to a CSV file"""
    import csv
    import os

    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, "w", newline="", encoding=encoding) as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✓ Generated {len(rows)} rows -> {filepath}")


if __name__ == "__main__":
    # Test the utilities
    print("Testing base generator utilities...")
    print(f"RUT: {generate_rut()}")
    print(f"Name: {generate_customer_name()}")
    print(f"Folio: {generate_folio()}")

    category, product, price = generate_product()
    print(f"Product: {product} ({category}) - ${format_chilean_number(price)}")

    date = generate_chilean_date(datetime(2024, 1, 1), datetime(2024, 12, 31))
    print(f"Date: {date.strftime('%d-%m-%Y')}")

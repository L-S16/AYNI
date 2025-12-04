#!/usr/bin/env python3
"""
Softland POS Sample Data Generator - Retail Sales Focus

Generates CSV files matching Softland retail POS export format.
Detection keywords: "fecha_venta", "total_venta", "cod_cliente", "boleta", "local"

Softland is one of Chile's most popular ERP/POS systems for retail,
used by supermarkets, pharmacies, and general stores.
This replaces Buk which is HR-focused, not retail.
"""

import random
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from base_generator import (
    generate_rut,
    generate_product,
    generate_folio,
    generate_transactions,
    format_chilean_number,
    save_csv,
)

# Softland retail configuration
LOCALES = [
    "LOCAL-001 Centro",
    "LOCAL-002 Mall",
    "LOCAL-003 Strip Center",
    "LOCAL-004 Barrio",
    "LOCAL-005 Terminal",
]

CAJEROS = ["CAJ001", "CAJ002", "CAJ003", "CAJ004", "CAJ005"]

MEDIOS_PAGO = [
    "EFE",  # Efectivo
    "DEB",  # Débito
    "CRE",  # Crédito
    "TRF",  # Transferencia
    "MIX",  # Mixto
]

ESTADOS = ["CERRADA", "CERRADA", "CERRADA", "ANULADA"]


def generate_softland_row(date: datetime) -> dict:
    """Generate a single Softland retail sales transaction"""
    category, product, unit_price = generate_product()
    quantity = random.randint(1, 8)

    # Calculate totals
    precio_lista = unit_price
    descuento = random.choice([0, 0, 0, 0, unit_price * 0.05, unit_price * 0.10])
    precio_final = precio_lista - descuento
    subtotal = precio_final * quantity
    iva = subtotal * 0.19
    total_venta = subtotal + iva

    # Transaction type
    tipo = random.choice(["BOL", "BOL", "BOL", "FAC"])  # Mostly boletas
    estado = random.choice(ESTADOS)

    return {
        "fecha_venta": date.strftime("%Y-%m-%d"),
        "hora_venta": f"{random.randint(8, 22):02d}:{random.randint(0, 59):02d}:{random.randint(0, 59):02d}",
        "local": random.choice(LOCALES),
        "terminal": f"T{random.randint(1, 6):02d}",
        "cajero": random.choice(CAJEROS),
        "tipo_doc": tipo,
        "num_boleta": generate_folio() if tipo == "BOL" else "",
        "num_factura": generate_folio() if tipo == "FAC" else "",
        "cod_cliente": generate_rut() if tipo == "FAC" else "CONSUMIDOR",
        "cod_producto": f"P{random.randint(10000, 99999)}",
        "desc_producto": product,
        "categoria": category,
        "cantidad": str(quantity),
        "precio_lista": format_chilean_number(precio_lista),
        "descuento": format_chilean_number(descuento),
        "precio_unit": format_chilean_number(precio_final),
        "subtotal": format_chilean_number(subtotal),
        "iva": format_chilean_number(iva),
        "total_venta": format_chilean_number(total_venta),
        "medio_pago": random.choice(MEDIOS_PAGO),
        "estado": estado,
    }


def generate_softland_samples(
    output_dir: Path,
    num_small: int = 50,
    num_medium: int = 500,
    num_large: int = 2000,
) -> None:
    """Generate Softland sample CSV files"""

    headers = [
        "fecha_venta",
        "hora_venta",
        "local",
        "terminal",
        "cajero",
        "tipo_doc",
        "num_boleta",
        "num_factura",
        "cod_cliente",
        "cod_producto",
        "desc_producto",
        "categoria",
        "cantidad",
        "precio_lista",
        "descuento",
        "precio_unit",
        "subtotal",
        "iva",
        "total_venta",
        "medio_pago",
        "estado",
    ]

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 11, 30)

    print("\n📊 Generating Softland SALES samples...")

    if num_small > 0:
        rows = generate_transactions(
            num_small, start_date, end_date, generate_softland_row
        )
        save_csv(output_dir / "softland_ventas_small.csv", headers, rows)

    if num_medium > 0:
        rows = generate_transactions(
            num_medium, start_date, end_date, generate_softland_row
        )
        save_csv(output_dir / "softland_ventas_medium.csv", headers, rows)

    if num_large > 0:
        rows = generate_transactions(
            num_large, start_date, end_date, generate_softland_row
        )
        save_csv(output_dir / "softland_ventas_large.csv", headers, rows)


if __name__ == "__main__":
    output_dir = Path(__file__).parent.parent / "softland"
    generate_softland_samples(output_dir)
    print("\n✅ Softland sales sample generation complete!")

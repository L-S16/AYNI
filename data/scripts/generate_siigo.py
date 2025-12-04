#!/usr/bin/env python3
"""
Siigo POS Sample Data Generator - Retail Sales Focus

Generates CSV files matching Siigo cloud POS retail sales format.
Detection keywords: "fecha_documento", "valor_total", "nit"

Siigo is a cloud-based accounting/POS platform popular in Chile and Colombia.
This generator focuses on RETAIL SALES transactions.
"""

import random
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from base_generator import (
    generate_rut,
    generate_product,
    generate_customer_name,
    generate_folio,
    generate_transactions,
    format_chilean_number,
    save_csv,
)

# Siigo retail configuration
PUNTOS_VENTA = [
    "PV-001 Tienda Principal",
    "PV-002 Sucursal Mall",
    "PV-003 Kiosco Centro",
    "PV-004 Local Barrio",
]

VENDEDORES = [
    "vendedor1@tienda.cl",
    "vendedor2@tienda.cl",
    "vendedor3@tienda.cl",
    "cajero1@tienda.cl",
]

MEDIOS_PAGO = [
    "Efectivo",
    "Tarjeta Débito",
    "Tarjeta Crédito",
    "Transferencia",
    "Mixto",
]


def generate_siigo_row(date: datetime) -> dict:
    """Generate a single Siigo retail sales transaction"""
    category, product, unit_price = generate_product()
    quantity = random.randint(1, 5)

    valor_neto = unit_price * quantity
    iva = valor_neto * 0.19
    valor_total = valor_neto + iva

    # Siigo uses "NIT" terminology (from Colombian origin) - maps to RUT in Chile
    tipo_doc = random.choice(["FV", "FV", "FV", "BOL"])  # Factura Venta or Boleta

    if tipo_doc == "FV":
        nit = generate_rut()
        cliente = generate_customer_name()
    else:
        nit = "66666666-6"
        cliente = "Consumidor Final"

    return {
        "fecha_documento": date.strftime("%Y-%m-%d"),
        "hora": f"{random.randint(9, 21):02d}:{random.randint(0, 59):02d}",
        "punto_venta": random.choice(PUNTOS_VENTA),
        "tipo_documento": tipo_doc,
        "numero_documento": generate_folio(),
        "nit": nit,
        "cliente": cliente,
        "cod_producto": f"ART{random.randint(1000, 9999)}",
        "producto": product,
        "categoria": category,
        "cantidad": str(quantity),
        "valor_unitario": format_chilean_number(unit_price),
        "valor_neto": format_chilean_number(valor_neto),
        "iva_19": format_chilean_number(iva),
        "valor_total": format_chilean_number(valor_total),
        "medio_pago": random.choice(MEDIOS_PAGO),
        "vendedor": random.choice(VENDEDORES),
        "estado": "Activo",
    }


def generate_siigo_samples(
    output_dir: Path,
    num_small: int = 50,
    num_medium: int = 500,
    num_large: int = 2000,
) -> None:
    """Generate Siigo sample CSV files"""

    headers = [
        "fecha_documento",
        "hora",
        "punto_venta",
        "tipo_documento",
        "numero_documento",
        "nit",
        "cliente",
        "cod_producto",
        "producto",
        "categoria",
        "cantidad",
        "valor_unitario",
        "valor_neto",
        "iva_19",
        "valor_total",
        "medio_pago",
        "vendedor",
        "estado",
    ]

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 11, 30)

    print("\n📊 Generating Siigo SALES samples...")

    if num_small > 0:
        rows = generate_transactions(
            num_small, start_date, end_date, generate_siigo_row
        )
        save_csv(output_dir / "siigo_ventas_small.csv", headers, rows)

    if num_medium > 0:
        rows = generate_transactions(
            num_medium, start_date, end_date, generate_siigo_row
        )
        save_csv(output_dir / "siigo_ventas_medium.csv", headers, rows)

    if num_large > 0:
        rows = generate_transactions(
            num_large, start_date, end_date, generate_siigo_row
        )
        save_csv(output_dir / "siigo_ventas_large.csv", headers, rows)


if __name__ == "__main__":
    output_dir = Path(__file__).parent.parent / "siigo"
    generate_siigo_samples(output_dir)
    print("\n✅ Siigo sales sample generation complete!")

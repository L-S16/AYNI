#!/usr/bin/env python3
"""
Defontana POS Sample Data Generator - Retail Sales Focus

Generates CSV files matching Defontana ERP sales/POS export format.
Detection keywords: "fecha venta", "total neto", "rut cliente", "folio", "sucursal"

Defontana is a popular Chilean ERP system used by retail SMBs.
This generator creates SALES TRANSACTION data (not accounting/payroll).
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

# Defontana retail configuration
SUCURSALES = [
    "Local Centro",
    "Local Mall Plaza",
    "Local Costanera",
    "Tienda Norte",
    "Tienda Sur",
    "Kiosco Estación",
]

VENDEDORES = [
    "María González",
    "Juan Pérez",
    "Ana Muñoz",
    "Carlos Silva",
    "Patricia Rojas",
    "Luis Díaz",
]

FORMAS_PAGO = [
    "Efectivo",
    "Débito",
    "Crédito Visa",
    "Crédito Mastercard",
    "Transferencia",
]

TIPOS_DOCUMENTO = ["Boleta", "Boleta", "Boleta", "Factura"]  # Mostly boletas for retail


def generate_defontana_row(date: datetime) -> dict:
    """Generate a single Defontana retail sales transaction"""
    category, product, unit_price = generate_product()
    quantity = random.randint(1, 5)

    # Calculate totals
    subtotal = unit_price * quantity
    discount_pct = random.choice([0, 0, 0, 0, 5, 10])  # Usually no discount
    discount = subtotal * (discount_pct / 100)
    total_neto = subtotal - discount
    iva = total_neto * 0.19
    total = total_neto + iva

    # Customer info (anonymous for boletas, RUT for facturas)
    tipo_doc = random.choice(TIPOS_DOCUMENTO)
    if tipo_doc == "Factura":
        rut_cliente = generate_rut()
        nombre_cliente = generate_customer_name()
    else:
        rut_cliente = "66.666.666-6"  # Generic consumer
        nombre_cliente = "Cliente General"

    return {
        "Fecha Venta": date.strftime("%d-%m-%Y"),
        "Hora": f"{random.randint(9, 21):02d}:{random.randint(0, 59):02d}",
        "Sucursal": random.choice(SUCURSALES),
        "Caja": f"Caja {random.randint(1, 4)}",
        "Folio": generate_folio(),
        "Tipo Doc": tipo_doc,
        "RUT Cliente": rut_cliente,
        "Nombre Cliente": nombre_cliente,
        "Código": f"SKU{random.randint(1000, 9999)}",
        "Producto": product,
        "Categoría": category,
        "Cantidad": str(quantity),
        "Precio Unit": format_chilean_number(unit_price),
        "Descuento %": f"{discount_pct}",
        "Total Neto": format_chilean_number(total_neto),
        "IVA": format_chilean_number(iva),
        "Total": format_chilean_number(total),
        "Forma Pago": random.choice(FORMAS_PAGO),
        "Vendedor": random.choice(VENDEDORES),
    }


def generate_defontana_samples(
    output_dir: Path,
    num_small: int = 50,
    num_medium: int = 500,
    num_large: int = 2000,
) -> None:
    """Generate Defontana sample CSV files"""

    headers = [
        "Fecha Venta",
        "Hora",
        "Sucursal",
        "Caja",
        "Folio",
        "Tipo Doc",
        "RUT Cliente",
        "Nombre Cliente",
        "Código",
        "Producto",
        "Categoría",
        "Cantidad",
        "Precio Unit",
        "Descuento %",
        "Total Neto",
        "IVA",
        "Total",
        "Forma Pago",
        "Vendedor",
    ]

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 11, 30)

    print("\n📊 Generating Defontana SALES samples...")

    if num_small > 0:
        rows = generate_transactions(
            num_small, start_date, end_date, generate_defontana_row
        )
        save_csv(output_dir / "defontana_ventas_small.csv", headers, rows)

    if num_medium > 0:
        rows = generate_transactions(
            num_medium, start_date, end_date, generate_defontana_row
        )
        save_csv(output_dir / "defontana_ventas_medium.csv", headers, rows)

    if num_large > 0:
        rows = generate_transactions(
            num_large, start_date, end_date, generate_defontana_row
        )
        save_csv(output_dir / "defontana_ventas_large.csv", headers, rows)


if __name__ == "__main__":
    output_dir = Path(__file__).parent.parent / "defontana"
    generate_defontana_samples(output_dir)
    print("\n✅ Defontana sales sample generation complete!")

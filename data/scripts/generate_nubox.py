#!/usr/bin/env python3
"""
Nubox POS Sample Data Generator - Retail Sales Invoicing

Generates CSV files matching Nubox electronic invoicing for retail sales.
Detection keywords: "FECHA", "MONTO", "DOCUMENTO", "RUT"

Nubox is a Chilean electronic invoicing (facturación electrónica) platform.
This generator focuses on SALES DOCUMENTS (boletas/facturas from retail).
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

# Nubox configuration (UPPERCASE convention)
TIPOS_DOCUMENTO = [
    "BOLETA ELECTRONICA",
    "BOLETA ELECTRONICA",
    "BOLETA ELECTRONICA",
    "FACTURA ELECTRONICA",
    "NOTA DE CREDITO",
]

ESTADOS_SII = ["ACEPTADO", "ACEPTADO", "ACEPTADO", "ACEPTADO", "PENDIENTE"]

COMUNAS = [
    "SANTIAGO",
    "PROVIDENCIA",
    "LAS CONDES",
    "ÑUÑOA",
    "VITACURA",
    "MAIPÚ",
    "LA FLORIDA",
]


def generate_nubox_row(date: datetime) -> dict:
    """Generate a single Nubox retail sales document"""
    category, product, unit_price = generate_product()
    quantity = random.randint(1, 6)

    neto = unit_price * quantity
    iva = neto * 0.19
    monto_total = neto + iva

    tipo_doc = random.choice(TIPOS_DOCUMENTO)
    is_factura = "FACTURA" in tipo_doc

    # For boletas, use generic receptor
    if is_factura:
        rut_receptor = generate_rut()
        razon_receptor = f"Empresa {generate_customer_name().split()[1]} SpA"
        giro = random.choice(["COMERCIO MINORISTA", "SERVICIOS", "RETAIL"])
    else:
        rut_receptor = "66.666.666-6"
        razon_receptor = "CONSUMIDOR FINAL"
        giro = ""

    return {
        "FECHA": date.strftime("%d/%m/%Y"),
        "HORA": f"{random.randint(9, 21):02d}:{random.randint(0, 59):02d}",
        "TIPO DOCUMENTO": tipo_doc,
        "FOLIO": generate_folio(),
        "RUT EMISOR": "76.123.456-7",  # Fixed company RUT
        "RAZON SOCIAL EMISOR": "Mi Tienda SpA",
        "RUT RECEPTOR": rut_receptor,
        "RAZON SOCIAL RECEPTOR": razon_receptor,
        "GIRO RECEPTOR": giro,
        "COMUNA": random.choice(COMUNAS),
        "PRODUCTO": product,
        "CATEGORIA": category,
        "CANTIDAD": str(quantity),
        "PRECIO UNITARIO": format_chilean_number(unit_price),
        "MONTO NETO": format_chilean_number(neto),
        "MONTO IVA": format_chilean_number(iva),
        "MONTO TOTAL": format_chilean_number(monto_total),
        "ESTADO SII": random.choice(ESTADOS_SII),
        "FORMA PAGO": random.choice(["EFECTIVO", "TARJETA", "TRANSFERENCIA"]),
    }


def generate_nubox_samples(
    output_dir: Path,
    num_small: int = 50,
    num_medium: int = 500,
    num_large: int = 2000,
) -> None:
    """Generate Nubox sample CSV files"""

    headers = [
        "FECHA",
        "HORA",
        "TIPO DOCUMENTO",
        "FOLIO",
        "RUT EMISOR",
        "RAZON SOCIAL EMISOR",
        "RUT RECEPTOR",
        "RAZON SOCIAL RECEPTOR",
        "GIRO RECEPTOR",
        "COMUNA",
        "PRODUCTO",
        "CATEGORIA",
        "CANTIDAD",
        "PRECIO UNITARIO",
        "MONTO NETO",
        "MONTO IVA",
        "MONTO TOTAL",
        "ESTADO SII",
        "FORMA PAGO",
    ]

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 11, 30)

    print("\n📊 Generating Nubox SALES samples...")

    if num_small > 0:
        rows = generate_transactions(
            num_small, start_date, end_date, generate_nubox_row
        )
        save_csv(output_dir / "nubox_ventas_small.csv", headers, rows)

    if num_medium > 0:
        rows = generate_transactions(
            num_medium, start_date, end_date, generate_nubox_row
        )
        save_csv(output_dir / "nubox_ventas_medium.csv", headers, rows)

    if num_large > 0:
        rows = generate_transactions(
            num_large, start_date, end_date, generate_nubox_row
        )
        save_csv(output_dir / "nubox_ventas_large.csv", headers, rows)


if __name__ == "__main__":
    output_dir = Path(__file__).parent.parent / "nubox"
    generate_nubox_samples(output_dir)
    print("\n✅ Nubox sales sample generation complete!")

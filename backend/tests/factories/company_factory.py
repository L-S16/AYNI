"""
Company test data factory.

Provides functions to generate:
- Valid Chilean RUTs with correct check digits
- Random company names across various industries
- Test vs production patterns
- Batch generation for multi-tenant testing
"""
import random


def calculate_rut_dv(rut_body: str) -> str:
    """
    Calculate Chilean RUT check digit (dígito verificador).

    Algorithm:
    1. Multiply each digit from right to left by 2, 3, 4, 5, 6, 7, 2, 3, ...
    2. Sum all products
    3. Calculate: 11 - (sum % 11)
    4. If result is 11, DV = 0; if 10, DV = K; otherwise DV = result

    Args:
        rut_body: RUT body without check digit (e.g., "12345678")

    Returns:
        str: Check digit (0-9 or K)

    Example:
        >>> calculate_rut_dv("12345678")
        '5'
    """
    suma = 0
    multiplo = 2

    for digit in reversed(rut_body):
        suma += int(digit) * multiplo
        multiplo += 1
        if multiplo > 7:
            multiplo = 2

    expected_dv = 11 - (suma % 11)

    if expected_dv == 11:
        return "0"
    elif expected_dv == 10:
        return "K"
    else:
        return str(expected_dv)


def validate_rut(rut: str) -> bool:
    """
    Validate Chilean RUT with check digit.

    Args:
        rut: Complete RUT with check digit (e.g., "12.345.678-5")

    Returns:
        bool: True if RUT is valid

    Example:
        >>> validate_rut("12.345.678-5")
        True
        >>> validate_rut("12.345.678-9")
        False
    """
    # Remove dots and dash
    clean_rut = rut.replace(".", "").replace("-", "")

    if len(clean_rut) < 2:
        return False

    body = clean_rut[:-1]
    dv = clean_rut[-1].upper()

    # Validate body contains only digits
    if not body.isdigit():
        return False

    expected_dv = calculate_rut_dv(body)

    return dv == expected_dv


def generate_valid_rut(min_value: int = 10000000, max_value: int = 25000000) -> str:
    """
    Generate a valid Chilean RUT with correct check digit.

    Args:
        min_value: Minimum RUT body value (default: 10M)
        max_value: Maximum RUT body value (default: 25M)

    Returns:
        str: Formatted RUT with check digit (e.g., "12.345.678-5")

    Example:
        >>> rut = generate_valid_rut()
        >>> assert validate_rut(rut)
    """
    rut_body = str(random.randint(min_value, max_value))
    dv = calculate_rut_dv(rut_body)

    # Format with dots and dash (Chilean standard)
    # 12345678-5 -> 12.345.678-5
    formatted = f"{rut_body[:-6]}.{rut_body[-6:-3]}.{rut_body[-3:]}-{dv}"

    return formatted


def generate_test_rut() -> str:
    """
    Generate a test RUT from predefined test patterns.

    Returns:
        str: Test RUT (one of the known test RUTs)

    Example:
        >>> test_rut = generate_test_rut()
        >>> assert test_rut in ["11.111.111-1", "99.999.999-9", "12.345.678-5"]
    """
    test_ruts = [
        "11.111.111-1",  # Valid test RUT
        "99.999.999-9",  # Valid test RUT
        "12.345.678-5",  # Valid test RUT
    ]
    return random.choice(test_ruts)


def generate_company_name(industry: str | None = None) -> str:
    """
    Generate a random company name.

    Args:
        industry: Optional industry to generate industry-specific name

    Returns:
        str: Generated company name

    Example:
        >>> name = generate_company_name("Retail")
        >>> assert "Test" in name or "Demo" in name
    """
    industries = {
        "Retail": [
            "Test Minimarket ABC",
            "Demo Supermercado Central",
            "Example Tienda Express",
            "Prueba Abarrotes del Sur",
        ],
        "Restaurant": [
            "Test Restaurante La Mesa",
            "Demo Café Gourmet",
            "Example Pizzería Artesanal",
            "Prueba Comida Rápida",
        ],
        "Services": [
            "Test Servicios Profesionales",
            "Demo Consultora Integral",
            "Example Asesorías Técnicas",
            "Prueba Soluciones Empresariales",
        ],
        "Manufacturing": [
            "Test Industria Manufacturera",
            "Demo Fábrica de Productos",
            "Example Producción Industrial",
            "Prueba Manufactura Chile",
        ],
    }

    # Default generic names
    generic_names = [
        "Test Company Alpha",
        "Demo Empresa Beta",
        "Example Business Gamma",
        "Prueba Negocio Delta",
    ]

    if industry and industry in industries:
        return random.choice(industries[industry])
    else:
        return random.choice(generic_names)


def generate_batch_companies(
    count: int, industry: str | None = None, use_test_ruts: bool = True
) -> list[dict]:
    """
    Generate a batch of company data for testing.

    Args:
        count: Number of companies to generate
        industry: Optional industry for all companies
        use_test_ruts: If True, use test RUT patterns; otherwise generate valid RUTs

    Returns:
        list[dict]: List of company data dictionaries

    Example:
        >>> companies = generate_batch_companies(5, industry="Retail")
        >>> assert len(companies) == 5
        >>> assert all(c["country"] == "Chile" for c in companies)
    """
    industries_list = ["Retail", "Restaurant", "Services", "Manufacturing"]

    companies = []
    for i in range(count):
        selected_industry = industry or random.choice(industries_list)

        company = {
            "name": generate_company_name(selected_industry),
            "identifier": generate_test_rut()
            if use_test_ruts
            else generate_valid_rut(),
            "country": "Chile",
            "industry": selected_industry,
            "timezone": "America/Santiago",
            "opt_in_benchmarking": random.choice([True, False]),
            "is_demo": False,
        }
        companies.append(company)

    return companies


def generate_demo_company() -> dict:
    """
    Generate demo company data for playground testing.

    Returns:
        dict: Demo company data

    Example:
        >>> demo = generate_demo_company()
        >>> assert demo["is_demo"] is True
        >>> assert "Demo" in demo["name"]
    """
    return {
        "name": "Demo Company - Playground",
        "identifier": "12.345.678-5",  # Test RUT
        "country": "Chile",
        "industry": "Demo",
        "timezone": "America/Santiago",
        "opt_in_benchmarking": False,
        "is_demo": True,
    }

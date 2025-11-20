"""
Chilean RUT (Rol Único Tributario) validation utility.

Implements the Module 11 algorithm for check digit validation.
RUT format: XX.XXX.XXX-X where X is the check digit (0-9 or K).

Examples of valid RUTs:
- 11.111.111-1
- 99.999.999-9
- 12.345.678-5
"""

import re


def clean_rut(rut: str) -> str:
    """
    Remove formatting characters from RUT (dots and dashes).

    Args:
        rut: RUT string with or without formatting

    Returns:
        Clean RUT with only digits and check digit

    Examples:
        >>> clean_rut("12.345.678-5")
        "123456785"
        >>> clean_rut("12345678-5")
        "123456785"
        >>> clean_rut("123456785")
        "123456785"
    """
    return rut.replace(".", "").replace("-", "").strip()


def format_rut(rut: str) -> str:
    """
    Format RUT to standard XX.XXX.XXX-X format.

    Args:
        rut: RUT string (clean or formatted)

    Returns:
        Formatted RUT

    Examples:
        >>> format_rut("123456785")
        "12.345.678-5"
        >>> format_rut("12.345.678-5")
        "12.345.678-5"
    """
    clean = clean_rut(rut)
    if len(clean) < 2:
        return rut  # Return as-is if too short

    # Split into body and check digit
    body = clean[:-1]
    check_digit = clean[-1]

    # Add thousand separators (dots)
    formatted_body = ""
    for i, digit in enumerate(reversed(body)):
        if i > 0 and i % 3 == 0:
            formatted_body = "." + formatted_body
        formatted_body = digit + formatted_body

    return f"{formatted_body}-{check_digit}"


def calculate_check_digit(rut_body: str) -> str:
    """
    Calculate expected check digit using Module 11 algorithm.

    Algorithm:
    1. Reverse the RUT body digits
    2. Multiply each digit by sequence 2,3,4,5,6,7 (cycling)
    3. Sum all products
    4. Calculate module 11 remainder
    5. Subtract remainder from 11
    6. Map result: 11->0, 10->K, otherwise->digit

    Args:
        rut_body: RUT number without check digit

    Returns:
        Expected check digit (0-9 or K)

    Examples:
        >>> calculate_check_digit("12345678")
        "5"
        >>> calculate_check_digit("11111111")
        "1"
    """
    if not rut_body.isdigit():
        raise ValueError("RUT body must contain only digits")

    total = 0
    multiplier = 2

    for digit in reversed(rut_body):
        total += int(digit) * multiplier
        multiplier += 1
        if multiplier > 7:
            multiplier = 2

    remainder = total % 11
    check_value = 11 - remainder

    # Map check value to digit
    if check_value == 11:
        return "0"
    elif check_value == 10:
        return "K"
    else:
        return str(check_value)


def validate_rut(rut: str) -> bool:
    """
    Validate Chilean RUT format and check digit.

    Args:
        rut: RUT string (formatted or unformatted)

    Returns:
        True if RUT is valid, False otherwise

    Examples:
        >>> validate_rut("12.345.678-5")
        True
        >>> validate_rut("11.111.111-1")
        True
        >>> validate_rut("12.345.678-9")
        False  # Wrong check digit
        >>> validate_rut("invalid")
        False
    """
    clean = clean_rut(rut)

    # Minimum length check (at least 2 characters: 1 digit + check digit)
    if len(clean) < 2:
        return False

    # Split into body and check digit
    body = clean[:-1]
    provided_digit = clean[-1].upper()

    # Validate body contains only digits
    if not body.isdigit():
        return False

    # Calculate expected check digit
    try:
        expected_digit = calculate_check_digit(body)
    except ValueError:
        return False

    # Compare
    return provided_digit == expected_digit


def validate_and_format_rut(rut: str) -> str:
    """
    Validate and format RUT in one operation.

    Args:
        rut: RUT string

    Returns:
        Formatted RUT if valid

    Raises:
        ValueError: If RUT is invalid with descriptive error message

    Examples:
        >>> validate_and_format_rut("123456785")
        "12.345.678-5"
        >>> validate_and_format_rut("12.345.678-5")
        "12.345.678-5"
        >>> validate_and_format_rut("12.345.678-9")
        Traceback (most recent call last):
        ...
        ValueError: Dígito verificador incorrecto
    """
    clean = clean_rut(rut)

    # Basic format validation
    if len(clean) < 2:
        raise ValueError("Formato de RUT inválido")

    if not re.match(r"^\d+[0-9Kk]$", clean):
        raise ValueError("Formato de RUT inválido")

    # Validate check digit
    if not validate_rut(rut):
        raise ValueError("Dígito verificador incorrecto")

    # Return formatted
    return format_rut(rut)

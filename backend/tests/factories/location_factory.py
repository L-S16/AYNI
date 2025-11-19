"""
Location test data factory.

Provides functions to generate:
- Realistic Chilean addresses
- Store names with numbering
- Primary/secondary locations
- Batch generation for multi-location testing
"""
import random

# Chilean cities and communes
CHILEAN_CITIES = [
    ("Santiago", ["Providencia", "Las Condes", "Vitacura", "Ñuñoa", "La Reina"]),
    ("Valparaíso", ["Viña del Mar", "Valparaíso", "Quilpué", "Villa Alemana"]),
    ("Concepción", ["Concepción", "Talcahuano", "Los Ángeles", "Chillán"]),
    ("La Serena", ["La Serena", "Coquimbo", "Ovalle"]),
    ("Temuco", ["Temuco", "Villarrica", "Pucón"]),
]

# Chilean street types
STREET_TYPES = ["Avenida", "Calle", "Pasaje", "Camino"]

# Chilean street names
STREET_NAMES = [
    "Providencia",
    "Apoquindo",
    "Las Condes",
    "Vitacura",
    "Bilbao",
    "Suecia",
    "Isidora Goyenechea",
    "Pedro de Valdivia",
    "Andrés Bello",
    "Santa María",
    "Libertador Bernardo O'Higgins",
    "Irarrázaval",
    "Vicuña Mackenna",
    "Tobalaba",
]


def generate_chilean_address(
    city: str | None = None, commune: str | None = None
) -> str:
    """
    Generate a realistic Chilean address.

    Args:
        city: Optional city name (default: random)
        commune: Optional commune name (default: random)

    Returns:
        str: Formatted Chilean address

    Example:
        >>> address = generate_chilean_address()
        >>> assert "," in address
        >>> assert "Chile" in address
    """
    # Select city and commune
    if not city:
        city_data = random.choice(CHILEAN_CITIES)
        city = city_data[0]
        commune = random.choice(city_data[1])
    elif not commune:
        # Find commune for given city
        for city_data in CHILEAN_CITIES:
            if city_data[0] == city:
                commune = random.choice(city_data[1])
                break
        else:
            commune = city  # Use city as commune if not found

    # Generate street
    street_type = random.choice(STREET_TYPES)
    street_name = random.choice(STREET_NAMES)
    street_number = random.randint(100, 9999)

    # Optional apartment/office
    has_apartment = random.choice([True, False])
    apartment = f", Oficina {random.randint(101, 999)}" if has_apartment else ""

    return f"{street_type} {street_name} {street_number}{apartment}, {commune}, {city}, Chile"


def generate_store_name(
    number: int | None = None, location_type: str = "Sucursal"
) -> str:
    """
    Generate a store name with numbering.

    Args:
        number: Optional store number (default: random 1-99)
        location_type: Type of location (Sucursal, Tienda, Almacén, etc.)

    Returns:
        str: Generated store name

    Example:
        >>> name = generate_store_name(5)
        >>> assert "5" in name
    """
    if number is None:
        number = random.randint(1, 99)

    location_types = {
        "Sucursal": f"Sucursal #{number}",
        "Tienda": f"Tienda #{number}",
        "Almacén": f"Almacén #{number}",
        "Local": f"Local #{number}",
        "Store": f"Store #{number}",
    }

    return location_types.get(location_type, f"{location_type} #{number}")


def generate_website_url(company_name: str | None = None) -> str:
    """
    Generate a test website URL.

    Args:
        company_name: Optional company name to use in URL

    Returns:
        str: Generated website URL

    Example:
        >>> url = generate_website_url("Test Company")
        >>> assert url.startswith("https://")
        >>> assert ".example.com" in url or ".cl" in url
    """
    if company_name:
        # Slugify company name
        slug = company_name.lower().replace(" ", "-").replace("test-", "").strip("-")
        return f"https://{slug}.example.com"
    else:
        domain = random.choice(["tienda", "store", "shop", "negocio"])
        return f"https://{domain}-test.example.com"


def generate_primary_location(company_name: str | None = None) -> dict:
    """
    Generate a primary location (Casa Matriz) data.

    Args:
        company_name: Optional company name for website generation

    Returns:
        dict: Primary location data

    Example:
        >>> location = generate_primary_location()
        >>> assert location["is_primary"] is True
        >>> assert location["name"] == "Casa Matriz"
    """
    return {
        "name": "Casa Matriz",
        "address": generate_chilean_address(city="Santiago", commune="Providencia"),
        "website": None,
        "is_primary": True,
    }


def generate_secondary_location(
    number: int = 1, location_type: str = "Sucursal"
) -> dict:
    """
    Generate a secondary location data.

    Args:
        number: Location number
        location_type: Type of location

    Returns:
        dict: Secondary location data

    Example:
        >>> location = generate_secondary_location(2)
        >>> assert location["is_primary"] is False
    """
    return {
        "name": generate_store_name(number, location_type),
        "address": generate_chilean_address(),
        "website": None,
        "is_primary": False,
    }


def generate_web_based_location(company_name: str | None = None) -> dict:
    """
    Generate a web-based location (no physical address).

    Args:
        company_name: Optional company name for website URL

    Returns:
        dict: Web-based location data

    Example:
        >>> location = generate_web_based_location("Test Company")
        >>> assert location["website"] is not None
        >>> assert location["address"] is None
    """
    return {
        "name": "Tienda Online",
        "address": None,
        "website": generate_website_url(company_name),
        "is_primary": False,
    }


def generate_batch_locations(
    count: int, include_primary: bool = True, include_web: bool = False
) -> list[dict]:
    """
    Generate a batch of location data for multi-location testing.

    Args:
        count: Number of locations to generate
        include_primary: If True, first location is Casa Matriz
        include_web: If True, last location is web-based

    Returns:
        list[dict]: List of location data dictionaries

    Example:
        >>> locations = generate_batch_locations(4, include_primary=True, include_web=True)
        >>> assert len(locations) == 4
        >>> assert locations[0]["is_primary"] is True
        >>> assert locations[-1]["website"] is not None
    """
    locations = []

    # Add primary location if requested
    if include_primary and count > 0:
        locations.append(generate_primary_location())
        count -= 1

    # Add web-based location if requested
    web_location = None
    if include_web and count > 0:
        web_location = generate_web_based_location()
        count -= 1

    # Generate remaining secondary locations
    for i in range(count):
        location_type = random.choice(["Sucursal", "Tienda", "Local"])
        locations.append(generate_secondary_location(i + 1, location_type))

    # Add web location at the end
    if web_location:
        locations.append(web_location)

    return locations


def generate_location_for_city(city: str, number: int = 1) -> dict:
    """
    Generate a location for a specific Chilean city.

    Args:
        city: City name
        number: Location number

    Returns:
        dict: Location data for the specified city

    Example:
        >>> location = generate_location_for_city("Valparaíso", 3)
        >>> assert "Valparaíso" in location["address"]
    """
    return {
        "name": generate_store_name(number),
        "address": generate_chilean_address(city=city),
        "website": None,
        "is_primary": False,
    }

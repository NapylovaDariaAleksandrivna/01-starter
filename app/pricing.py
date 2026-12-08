"""Server-side validation and pricing. Client-submitted amounts are ignored."""

from __future__ import annotations

from .catalog import Service


class ValidationError(ValueError):
    """Raised when a request contains invalid business data."""


def discount_rate(subtotal_minor: int) -> int:
    """The MVP has no discounts."""
    return 0


def normalize_client_name(value) -> str:
    """Validate and trim a client name (1-80 printable ASCII characters)."""
    if not isinstance(value, str):
        raise ValidationError("client_name must be a string.")
    name = value.strip()
    if not 1 <= len(name) <= 80:
        raise ValidationError("client_name must contain 1 to 80 printable ASCII characters.")
    if any(ord(char) < 32 or ord(char) > 126 for char in name):
        raise ValidationError("client_name must contain only printable ASCII characters.")
    return name


def calculate_pricing(items, catalog: dict[int, Service]) -> dict:
    """Validate items and calculate every amount from the server-side catalog."""
    if not isinstance(items, list) or not items:
        raise ValidationError("items must be a non-empty array.")

    priced_items: list[dict] = []
    seen_ids: set[int] = set()

    for item in items:
        if not isinstance(item, dict):
            raise ValidationError("Each item must be an object.")

        service_id = item.get("service_id")
        quantity = item.get("quantity")
        if type(service_id) is not int:
            raise ValidationError("service_id must be an integer.")
        if type(quantity) is not int:
            raise ValidationError("quantity must be an integer.")
        if not 1 <= quantity <= 100:
            raise ValidationError("quantity must be between 1 and 100.")
        if service_id in seen_ids:
            raise ValidationError(f"Duplicate service_id {service_id}.")
        seen_ids.add(service_id)

        service = catalog.get(service_id)
        if service is None:
            raise ValidationError(f"Unknown service_id {service_id}.")

        line_total_minor = service.unit_price_minor * quantity
        priced_items.append(
            {
                "service_id": service.id,
                "name": service.name,
                "quantity": quantity,
                "unit_price_minor": service.unit_price_minor,
                "line_total_minor": line_total_minor,
            }
        )

    subtotal_minor = sum(item["line_total_minor"] for item in priced_items)
    rate = discount_rate(subtotal_minor)
    discount_minor = 0
    total_minor = subtotal_minor - discount_minor

    return {
        "items": priced_items,
        "subtotal_minor": subtotal_minor,
        "discount_rate": rate,
        "discount_minor": discount_minor,
        "total_minor": total_minor,
    }

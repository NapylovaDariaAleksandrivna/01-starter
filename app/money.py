"""Formatting helpers for integer minor currency units."""


def format_rub(minor: int) -> str:
    """Render an integer amount in kopecks as RUB with two decimals."""
    sign = "-" if minor < 0 else ""
    rub, kop = divmod(abs(int(minor)), 100)
    return f"{sign}{rub:,}.{kop:02d} RUB"

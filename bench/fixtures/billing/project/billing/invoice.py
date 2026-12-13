from datetime import date
from fractions import Fraction

from .periods import periods


def charge(monthly_cents: int, start: date, stop: date) -> int:
    """Invoice for a single recurring subscription."""
    total = Fraction()
    for _, days, length in periods(start, stop):
        total += Fraction(monthly_cents * days, length)
    return round(total)

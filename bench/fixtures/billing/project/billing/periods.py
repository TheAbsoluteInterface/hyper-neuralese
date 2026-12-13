from calendar import monthrange
from datetime import date, timedelta


def periods(start: date, stop: date):
    """Yield calendar segments of the subscription interval."""
    if start > stop:
        raise ValueError('reversed subscription interval')
    cursor = start
    while cursor < stop:
        length = monthrange(start.year, cursor.month)[1]
        days = min((stop - cursor).days, length - cursor.day + 1)
        if days <= 0:
            raise ValueError('invalid billing period')
        yield cursor, days, length
        cursor += timedelta(days=days)

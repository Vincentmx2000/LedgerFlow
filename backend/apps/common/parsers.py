"""Precision-safe decimal and date parsing helpers."""
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

TWO_PLACES = Decimal("0.01")


def parse_decimal(value, default=None):
    """Parse numeric value into a quantized Decimal(0.01) or return `default` on failure."""
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return default
    try:
        dec = Decimal(str(value).strip())
        if dec.is_nan() or dec.is_infinite():
            return default
        return dec.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, TypeError):
        return default


def parse_iso_datetime(value, default_now=False):
    """Parse ISO date or datetime string into a timezone-aware datetime."""
    if not value:
        return timezone.now() if default_now else None
    if isinstance(value, datetime):
        return timezone.make_aware(value, dt_timezone.utc) if timezone.is_naive(value) else value

    raw = str(value).strip()
    if not raw:
        return timezone.now() if default_now else None

    dt = parse_datetime(raw)
    if dt is not None:
        return timezone.make_aware(dt, dt_timezone.utc) if timezone.is_naive(dt) else dt

    d = parse_date(raw)
    if d is not None:
        return datetime(d.year, d.month, d.day, tzinfo=dt_timezone.utc)

    # Support trailing 'Z' explicitly on older formats if needed
    try:
        normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
        dt = datetime.fromisoformat(normalized)
        return timezone.make_aware(dt, dt_timezone.utc) if timezone.is_naive(dt) else dt
    except ValueError:
        return None


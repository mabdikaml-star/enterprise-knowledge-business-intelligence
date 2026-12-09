"""
backend/utils/formatting.py
---------------------------
South African formatting helpers.

* Currency : ZAR with a space as the thousands separator and a comma as the
             decimal separator (R 1 234,56) — the convention used on SA invoices.
* Dates    : DD/MM/YYYY everywhere in the interface.
* Months   : ISO "2026-11" <-> human "November 2026".
"""

import calendar
from datetime import date, datetime
from decimal import Decimal


# ---------------------------------------------------------------------------
# Currency
# ---------------------------------------------------------------------------
def zar(amount) -> str:
    """Format a number as South African Rand, e.g. 'R 1 234,56'."""
    if amount is None:
        return "—"
    try:
        value = float(amount)
    except (TypeError, ValueError):
        return "—"
    whole, decimals = f"{value:,.2f}".split(".")
    return f"R {whole.replace(',', ' ')},{decimals}"


def zar_compact(amount) -> str:
    """Compact Rand for chart axes and KPI cards: R 1,2m / R 850k."""
    if amount is None:
        return "—"
    value = float(amount)
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 1_000_000:
        return f"{sign}R {value / 1_000_000:.1f}m".replace(".", ",")
    if value >= 1_000:
        return f"{sign}R {value / 1_000:.0f}k"
    return f"{sign}R {value:.0f}"


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------
def sa_date(value) -> str:
    """Accept date/datetime/ISO string and return DD/MM/YYYY."""
    if value is None:
        return "—"
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime("%d/%m/%Y")


def sa_datetime(value) -> str:
    """Accept datetime/ISO string and return DD/MM/YYYY HH:MM."""
    if value is None:
        return "—"
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.strftime("%d/%m/%Y %H:%M")


# ---------------------------------------------------------------------------
# Months
# ---------------------------------------------------------------------------
def month_label(ym: str) -> str:
    """'2026-11' -> 'November 2026'."""
    try:
        year, month = int(ym[:4]), int(ym[5:7])
        return f"{calendar.month_name[month]} {year}"
    except (ValueError, TypeError):
        return ym or "—"


def shift_month(ym: str, months: int) -> str:
    """Shift an ISO month string by N months ('2026-11', -1) -> '2026-10'."""
    year, month = int(ym[:4]), int(ym[5:7])
    total = year * 12 + (month - 1) + months
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def iso_month(value: date | datetime) -> str:
    """date/datetime -> 'YYYY-MM'."""
    if isinstance(value, datetime):
        value = value.date()
    return f"{value.year:04d}-{value.month:02d}"


def today_iso() -> str:
    return date.today().isoformat()

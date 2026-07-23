"""SET Trading Calendar — market holidays, trading hours, market status."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


# Official SET trading hours (Bangkok time, UTC+7)
MORNING_OPEN = time(10, 0)
MORNING_CLOSE = time(12, 30)
AFTERNOON_OPEN = time(14, 0)
AFTERNOON_CLOSE = time(17, 0)


class Calendar:
    """SET trading calendar with market-hours awareness.

    Knows when the market is open/closed, Thai public holidays,
    and provides smart cache TTL recommendations.

    Don't instantiate directly — use :attr:`ThaistockClient.calendar`.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache = session.cache

    # -- Market status -------------------------------------------------

    def is_market_open(self, dt: datetime | None = None) -> bool:
        """Check if the SET market is currently open.

        Args:
            dt: Datetime to check (defaults to now, Bangkok time).

        Returns:
            True if the market is open for trading right now.
        """
        if dt is None:
            from datetime import timezone

            dt = datetime.now(timezone(timedelta(hours=7)))

        # Weekends
        if dt.weekday() >= 5:  # Saturday=5, Sunday=6
            return False

        # Check if it's a holiday
        if self.is_holiday(dt.date()):
            return False

        t = dt.time()
        return (MORNING_OPEN <= t <= MORNING_CLOSE) or (
            AFTERNOON_OPEN <= t <= AFTERNOON_CLOSE
        )

    def is_market_open_today(self) -> bool:
        """Check if the market is open today."""
        return self.is_market_open()

    def next_open(self, dt: datetime | None = None) -> datetime:
        """Find the next market open datetime.

        Args:
            dt: Reference datetime (defaults to now).

        Returns:
            Next datetime when the market opens.
        """
        if dt is None:
            from datetime import timezone

            dt = datetime.now(timezone(timedelta(hours=7)))

        # Walk forward day by day until we find an open day
        check = dt.replace(hour=10, minute=0, second=0, microsecond=0)
        if check < dt:
            check += timedelta(days=1)

        while True:
            if check.weekday() < 5 and not self.is_holiday(check.date()):
                return check
            check += timedelta(days=1)

    # -- Holidays ------------------------------------------------------

    def is_holiday(self, d: date) -> bool:
        """Check if a date is a SET holiday.

        Covers major Thai public holidays. Full accuracy requires
        the official SET calendar (updated annually).

        Args:
            d: Date to check.

        Returns:
            True if the market is closed on this date.
        """
        return d in _get_holidays(d.year)

    def get_holidays(self, year: int) -> list[date]:
        """Get all SET holidays for a given year.

        Args:
            year: Calendar year.

        Returns:
            List of holiday dates.
        """
        return sorted(_get_holidays(year))

    # -- Smart cache TTL -----------------------------------------------

    def smart_cache_ttl(
        self, live_ttl: int = 30, closed_ttl: int = 86400
    ) -> int:
        """Get the appropriate cache TTL based on market status.

        During trading hours: short TTL (data changes frequently).
        Outside trading hours: long TTL (data is static).

        Args:
            live_ttl: TTL in seconds when market is open.
            closed_ttl: TTL in seconds when market is closed.

        Returns:
            Appropriate TTL in seconds.
        """
        return live_ttl if self.is_market_open() else closed_ttl

    # -- Trading sessions ----------------------------------------------

    @property
    def morning_session(self) -> tuple[time, time]:
        """Morning trading session (10:00-12:30 Bangkok time)."""
        return (MORNING_OPEN, MORNING_CLOSE)

    @property
    def afternoon_session(self) -> tuple[time, time]:
        """Afternoon trading session (14:00-17:00 Bangkok time)."""
        return (AFTERNOON_OPEN, AFTERNOON_CLOSE)


def _get_holidays(year: int) -> set[date]:
    """Return SET holidays for a given year.

    Note: Some holidays shift (e.g., Songkran). This covers fixed
    and well-known dates. Production use should verify against
    the official SET calendar.
    """
    holidays: set[date] = set()

    # Fixed-date Thai public holidays
    fixed = [
        (1, 1),    # New Year's Day
        (1, 2),    # New Year's Day (extended)
        (4, 6),    # Chakri Day
        (4, 13),   # Songkran
        (4, 14),   # Songkran
        (4, 15),   # Songkran
        (5, 1),    # Labour Day (sometimes market open, but usually closed)
        (5, 4),    # Coronation Day
        (6, 3),    # HM Queen's Birthday
        (7, 28),   # HM King's Birthday
        (8, 12),   # HM Queen Mother's Birthday / Mother's Day
        (10, 13),  # HM King Bhumibol Memorial Day
        (10, 23),  # Chulalongkorn Day
        (12, 5),   # Father's Day / HM King Bhumibol's Birthday
        (12, 10),  # Constitution Day
        (12, 31),  # New Year's Eve
    ]

    for m, d in fixed:
        try:
            holidays.add(date(year, m, d))
        except ValueError:
            pass

    # Substitution holidays: if a holiday falls on Sat/Sun, Monday is also a holiday
    extras: set[date] = set()
    for h in list(holidays):
        wd = h.weekday()
        if wd == 5:  # Saturday → Monday
            extras.add(h + __import__("datetime").timedelta(days=2))
        elif wd == 6:  # Sunday → Monday
            extras.add(h + __import__("datetime").timedelta(days=1))
    holidays.update(extras)

    # Makha Bucha, Visakha Bucha, Asahna Bucha (lunar — approximate)
    lunar_approx = {
        2024: [(2, 24), (5, 22), (7, 20)],
        2025: [(2, 12), (5, 11), (7, 10)],
        2026: [(3, 3), (5, 31), (7, 29)],
    }
    if year in lunar_approx:
        for m, d in lunar_approx[year]:
            holidays.add(date(year, m, d))

    return holidays

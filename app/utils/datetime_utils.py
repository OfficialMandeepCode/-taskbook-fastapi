"""
Module: app.utils.datetime_utils

Purpose:
    Provide the single, canonical way to obtain the current time as a
    timezone-aware UTC ``datetime``, avoiding naive-datetime bugs.

Responsibilities:
    - Return timezone-aware ``datetime`` objects anchored to UTC.
    - Normalize datetimes that may come back naive from the database
      driver into timezone-aware UTC values before they are compared.

Usage:
    from app.utils.datetime_utils import utc_now, ensure_utc

    expires_at = utc_now() + timedelta(days=7)
    is_expired = ensure_utc(record.expires_at) < utc_now()

Example:
    >>> from app.utils.datetime_utils import utc_now
    >>> utc_now().tzinfo is not None
    True

Dependencies:
    - Standard library ``datetime``.

Notes:
    - Always compare/store timestamps as timezone-aware UTC values;
      mixing naive and aware datetimes raises ``TypeError`` on
      comparison and is a common source of subtle expiry bugs.
    - SQLite (used by the test suite) does not have a real
      timezone-aware timestamp type: a value written with ``tzinfo`` set
      can come back naive after a round trip. ``ensure_utc`` guards
      every comparison against that, assuming a naive value already
      represents UTC (true for every timestamp this application writes).

Author:
    TODO: Assign author name <author@example.com>
"""

from datetime import UTC, datetime


def utc_now() -> datetime:
    """Return the current time as a timezone-aware UTC datetime.

    Args:
        None.

    Returns:
        datetime: The current UTC time, with ``tzinfo`` set to
        ``timezone.utc``.

    Raises:
        None.

    Example:
        >>> utc_now().tzinfo is not None
        True
    """
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """Return a timezone-aware, UTC version of a possibly-naive datetime.

    Args:
        value (datetime): A datetime that may or may not carry ``tzinfo``.

    Returns:
        datetime: ``value`` unchanged if it is already timezone-aware;
        otherwise ``value`` with ``tzinfo`` set to ``timezone.utc``
        (the value's wall-clock fields are assumed to already represent
        UTC, which holds for every timestamp this application persists).

    Raises:
        None.

    Example:
        >>> from datetime import datetime
        >>> ensure_utc(datetime(2026, 1, 1)).tzinfo is not None
        True
    """
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value

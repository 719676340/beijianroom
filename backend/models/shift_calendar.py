"""Shift calendar data access functions.

Provides DAO functions for the shift_calendar table following the same
pattern as other DAO modules: functions take a db connection as parameter,
use raw SQL with sqlite3.Row.
"""


def get_month_shifts(year, month, db):
    """Get all shift calendar records for a given month.

    Args:
        year: Integer year (e.g. 2026).
        month: Integer month (1-12).
        db: A sqlite3 connection with row_factory set.

    Returns:
        A list of dicts with keys: id, year, month, day, shift_name,
        class_name, created_at.
    """
    rows = db.execute(
        '''SELECT * FROM shift_calendar
           WHERE year = ? AND month = ?
           ORDER BY day, shift_name''',
        (year, month)
    ).fetchall()

    return [
        {
            'id': row['id'],
            'year': row['year'],
            'month': row['month'],
            'day': row['day'],
            'shift_name': row['shift_name'],
            'class_name': row['class_name'],
            'created_at': row['created_at'],
        }
        for row in rows
    ]


def set_shifts(records, db):
    """Batch set shift calendar entries using INSERT OR REPLACE (upsert).

    Args:
        records: A list of dicts, each with keys:
                 year, month, day, shift_name, class_name.
        db: A sqlite3 connection with row_factory set.

    Returns:
        A list of dicts representing the inserted/updated records.
    """
    for rec in records:
        db.execute(
            '''INSERT OR REPLACE INTO shift_calendar
               (year, month, day, shift_name, class_name)
               VALUES (?, ?, ?, ?, ?)''',
            (rec['year'], rec['month'], rec['day'],
             rec['shift_name'], rec['class_name'])
        )
    db.commit()

    # Fetch all affected records for the months involved
    result = []
    seen_months = set()
    for rec in records:
        key = (rec['year'], rec['month'])
        if key not in seen_months:
            seen_months.add(key)
            result.extend(get_month_shifts(rec['year'], rec['month'], db))

    return result

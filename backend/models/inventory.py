"""Low-stock warnings data access functions.

Provides DAO functions for the low_stock_warnings table.
"""


def create_warning(spare_part_id, model_name, category, stock_qty, safety_stock, db):
    """Insert a low-stock warning record.

    Args:
        spare_part_id: Integer FK to spare_parts.id.
        model_name: String name of the spare part model.
        category: String category name.
        stock_qty: Integer current stock after deduction.
        safety_stock: Integer safety threshold that was breached.
        db: A sqlite3 connection with row_factory set.

    Returns:
        The last row id inserted.
    """
    cursor = db.execute(
        '''INSERT INTO low_stock_warnings
           (spare_part_id, model_name, category, stock_qty, safety_stock)
           VALUES (?, ?, ?, ?, ?)''',
        (spare_part_id, model_name, category, stock_qty, safety_stock)
    )
    return cursor.lastrowid


def list_warnings(db, start_date=None, end_date=None, page=1, per_page=20):
    """Return paginated low-stock warning records with optional date filtering.

    Args:
        db: A sqlite3 connection with row_factory set.
        start_date: Optional date string 'YYYY-MM-DD' for range start.
        end_date: Optional date string 'YYYY-MM-DD' for range end.
        page: 1-based page number (default 1).
        per_page: Records per page (default 20, max 100).

    Returns:
        A dict with keys: warnings (list), total (int), page (int), total_pages (int).
        Each warning dict has: id, spare_part_id, model_name, category,
        stock_qty, safety_stock, created_at.
    """
    conditions = []
    params = []

    if start_date:
        conditions.append("date(created_at) >= ?")
        params.append(start_date)

    if end_date:
        conditions.append("date(created_at) <= ?")
        params.append(end_date)

    where_clause = ''
    if conditions:
        where_clause = 'WHERE ' + ' AND '.join(conditions)

    # Count total
    count_query = f'SELECT COUNT(*) AS cnt FROM low_stock_warnings {where_clause}'
    total_row = db.execute(count_query, params).fetchone()
    total = total_row['cnt']

    # Clamp per_page
    per_page = min(per_page, 100)
    offset = (page - 1) * per_page
    total_pages = (total + per_page - 1) // per_page if total > 0 else 1

    # Fetch page
    rows = db.execute(
        f'''SELECT id, spare_part_id, model_name, category, stock_qty, safety_stock, created_at
           FROM low_stock_warnings
           {where_clause}
           ORDER BY created_at DESC
           LIMIT ? OFFSET ?''',
        params + [per_page, offset]
    ).fetchall()

    warnings = [
        {
            'id': row['id'],
            'spare_part_id': row['spare_part_id'],
            'model_name': row['model_name'],
            'category': row['category'],
            'stock_qty': row['stock_qty'],
            'safety_stock': row['safety_stock'],
            'created_at': row['created_at'],
        }
        for row in rows
    ]

    return {
        'warnings': warnings,
        'total': total,
        'page': page,
        'total_pages': total_pages,
    }
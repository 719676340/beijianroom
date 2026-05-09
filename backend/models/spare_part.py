"""Spare part data access functions.

Provides DAO functions for the spare_parts table following the same
pattern as employee.py: functions take a db connection as parameter.
"""


def find_by_category(category_name, db):
    """Find all spare part models in a given category.

    Args:
        category_name: The category to search for (e.g. '切刀类').
        db: A sqlite3 connection with row_factory set.

    Returns:
        A list of dicts with keys: id, category, model_name, spec,
        stock_qty, safety_stock. Returns empty list if none found.
    """
    rows = db.execute(
        'SELECT * FROM spare_parts WHERE category = ? ORDER BY id',
        (category_name,)
    ).fetchall()

    return [
        {
            'id': row['id'],
            'category': row['category'],
            'model_name': row['model_name'],
            'spec': row['spec'],
            'stock_qty': row['stock_qty'],
            'safety_stock': row['safety_stock'],
        }
        for row in rows
    ]


def find_by_id(pk, db):
    """Find a spare part by its primary key id.

    Args:
        pk: Integer primary key.
        db: A sqlite3 connection with row_factory set.

    Returns:
        A dict with keys: id, category, model_name, spec, stock_qty,
        safety_stock. Returns None if not found.
    """
    row = db.execute(
        'SELECT * FROM spare_parts WHERE id = ?',
        (pk,)
    ).fetchone()

    if row is None:
        return None

    return {
        'id': row['id'],
        'category': row['category'],
        'model_name': row['model_name'],
        'spec': row['spec'],
        'stock_qty': row['stock_qty'],
        'safety_stock': row['safety_stock'],
    }


def deduct_stock(spare_part_id, quantity, db):
    """Atomically deduct stock from a spare part.

    Uses atomic UPDATE pattern: only deducts if stock_qty >= quantity.
    This prevents race conditions and overselling.

    Args:
        spare_part_id: Integer primary key of the spare part.
        quantity: Integer quantity to deduct.
        db: A sqlite3 connection with row_factory set.

    Returns:
        cursor.rowcount: 1 if deduction succeeded, 0 if insufficient stock.
    """
    cursor = db.execute(
        'UPDATE spare_parts SET stock_qty = stock_qty - ? '
        'WHERE id = ? AND stock_qty >= ?',
        (quantity, spare_part_id, quantity)
    )
    return cursor.rowcount


def find_all_categories(db):
    """Return distinct spare part categories ordered alphabetically.

    Args:
        db: A sqlite3 connection with row_factory set.

    Returns:
        A list of category name strings.
    """
    rows = db.execute(
        'SELECT DISTINCT category FROM spare_parts ORDER BY category'
    ).fetchall()
    return [row['category'] for row in rows]


def list_all_inventory(db):
    """Return all spare parts with current stock and safety levels.

    Args:
        db: A sqlite3 connection with row_factory set.

    Returns:
        A list of dicts with keys: id, category, model_name, spec,
        stock_qty, safety_stock. Ordered by category, then model_name.
    """
    rows = db.execute(
        'SELECT id, category, model_name, spec, stock_qty, safety_stock '
        'FROM spare_parts ORDER BY category, model_name'
    ).fetchall()

    return [
        {
            'id': row['id'],
            'category': row['category'],
            'model_name': row['model_name'],
            'spec': row['spec'],
            'stock_qty': row['stock_qty'],
            'safety_stock': row['safety_stock'],
        }
        for row in rows
    ]


def update_safety_stock(spare_part_id, safety_stock, db):
    """Update safety_stock for a spare part.

    Args:
        spare_part_id: Integer primary key.
        safety_stock: Non-negative integer.
        db: A sqlite3 connection with row_factory set.

    Returns:
        cursor.rowcount: 1 if updated, 0 if not found.
    """
    cursor = db.execute(
        'UPDATE spare_parts SET safety_stock = ? WHERE id = ?',
        (safety_stock, spare_part_id)
    )
    return cursor.rowcount


def create_spare_part(category, model_name, spec, stock_qty, safety_stock, db):
    """Create a new spare part.

    Args:
        category: Category name (e.g. '切刀类').
        model_name: Model name string.
        spec: Specification string.
        stock_qty: Initial stock quantity (non-negative integer).
        safety_stock: Safety stock level (non-negative integer).
        db: A sqlite3 connection with row_factory set.

    Returns:
        The new row id (lastrowid).
    """
    cursor = db.execute(
        'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) VALUES (?, ?, ?, ?, ?)',
        (category, model_name, spec, stock_qty, safety_stock)
    )
    return cursor.lastrowid


def update_spare_part(pk, model_name, spec, stock_qty, safety_stock, db):
    """Update an existing spare part.

    Args:
        pk: Integer primary key of the spare part to update.
        model_name: New model name string.
        spec: New specification string.
        stock_qty: New stock quantity (non-negative integer).
        safety_stock: New safety stock level (non-negative integer).
        db: A sqlite3 connection with row_factory set.

    Returns:
        cursor.rowcount: 1 if updated, 0 if not found.
    """
    cursor = db.execute(
        'UPDATE spare_parts SET model_name = ?, spec = ?, stock_qty = ?, safety_stock = ? WHERE id = ?',
        (model_name, spec, stock_qty, safety_stock, pk)
    )
    return cursor.rowcount


def delete_spare_part(pk, db):
    """Delete a spare part by primary key.

    Args:
        pk: Integer primary key.
        db: A sqlite3 connection with row_factory set.

    Returns:
        cursor.rowcount: 1 if deleted, 0 if not found.
    """
    cursor = db.execute('DELETE FROM spare_parts WHERE id = ?', (pk,))
    return cursor.rowcount


def adjust_stock(spare_part_id, delta, db):
    """Atomically adjust stock by a signed delta (positive = increase, negative = decrease).

    Args:
        spare_part_id: Integer primary key of the spare part.
        delta: Integer positive to increase, negative to decrease.
        db: A sqlite3 connection with row_factory set.

    Returns:
        A dict with keys: spare_part_id, old_stock, new_stock, rowcount (1 if found, 0 if not).
    """
    # First get current stock
    row = db.execute(
        'SELECT stock_qty FROM spare_parts WHERE id = ?',
        (spare_part_id,)
    ).fetchone()
    if row is None:
        return {'spare_part_id': spare_part_id, 'old_stock': None, 'new_stock': None, 'rowcount': 0}

    old_stock = row['stock_qty']
    new_stock = old_stock + delta

    cursor = db.execute(
        'UPDATE spare_parts SET stock_qty = ? WHERE id = ?',
        (new_stock, spare_part_id)
    )
    return {
        'spare_part_id': spare_part_id,
        'old_stock': old_stock,
        'new_stock': new_stock,
        'rowcount': cursor.rowcount
    }

"""YOLO class mapping data access functions.

Provides DAO functions for the yolo_class_mappings table following the same
pattern as spare_part.py: functions take a db connection as parameter.
"""


def find_all(db):
    """Return all YOLO class mappings ordered by yolo_class_id.

    Args:
        db: A sqlite3 connection with row_factory set.

    Returns:
        A list of dicts with keys: id, yolo_class_id, category_name.
    """
    rows = db.execute(
        'SELECT * FROM yolo_class_mappings ORDER BY yolo_class_id'
    ).fetchall()
    return [{'id': row['id'], 'yolo_class_id': row['yolo_class_id'], 'category_name': row['category_name']} for row in rows]


def find_by_class_id(yolo_class_id, db):
    """Find a mapping by YOLO class ID.

    Args:
        yolo_class_id: Integer YOLO class ID.
        db: A sqlite3 connection with row_factory set.

    Returns:
        A dict with keys: id, yolo_class_id, category_name. Returns None if not found.
    """
    row = db.execute(
        'SELECT * FROM yolo_class_mappings WHERE yolo_class_id = ?',
        (yolo_class_id,)
    ).fetchone()
    if row is None:
        return None
    return {'id': row['id'], 'yolo_class_id': row['yolo_class_id'], 'category_name': row['category_name']}


def upsert_mapping(yolo_class_id, category_name, db):
    """Insert or update a YOLO class mapping.

    Uses INSERT OR REPLACE for idempotent upsert.

    Args:
        yolo_class_id: Integer YOLO class ID.
        category_name: Chinese category name.
        db: A sqlite3 connection with row_factory set.

    Returns:
        cursor.rowcount: 1 if succeeded.
    """
    cursor = db.execute(
        'INSERT OR REPLACE INTO yolo_class_mappings (yolo_class_id, category_name) VALUES (?, ?)',
        (yolo_class_id, category_name)
    )
    return cursor.rowcount


def delete_mapping(yolo_class_id, db):
    """Delete a YOLO class mapping by yolo_class_id.

    Args:
        yolo_class_id: Integer YOLO class ID.
        db: A sqlite3 connection with row_factory set.

    Returns:
        cursor.rowcount: 1 if deleted, 0 if not found.
    """
    cursor = db.execute(
        'DELETE FROM yolo_class_mappings WHERE yolo_class_id = ?',
        (yolo_class_id,)
    )
    return cursor.rowcount


def delete_all(db):
    """Delete all YOLO class mappings.

    Used before re-seeding from a new model upload to ensure
    stale mappings from a previous model are removed.

    Args:
        db: A sqlite3 connection with row_factory set.

    Returns:
        cursor.rowcount: number of rows deleted.
    """
    cursor = db.execute('DELETE FROM yolo_class_mappings')
    return cursor.rowcount

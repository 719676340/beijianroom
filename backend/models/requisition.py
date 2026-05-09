"""Requisition data access functions.

Provides DAO functions for the requisitions table following the same
pattern as employee.py: functions take a db connection as parameter.
"""


def create_requisition(employee_id, spare_part_id, quantity, photo_path,
                       class_name, shift_name, db):
    """Create a new requisition record.

    Args:
        employee_id: Integer FK to employees table.
        spare_part_id: Integer FK to spare_parts table.
        quantity: Integer quantity (must be > 0).
        photo_path: String path to the captured photo.
        class_name: String shift class name (e.g. '甲班').
        shift_name: String shift name (e.g. '早班').
        db: A sqlite3 connection with row_factory set.

    Returns:
        A dict with keys: id, employee_id, spare_part_id, quantity,
        photo_path, class_name, shift_name, created_at.
    """
    cursor = db.execute(
        '''INSERT INTO requisitions
           (employee_id, spare_part_id, quantity, photo_path, class_name, shift_name)
           VALUES (?, ?, ?, ?, ?, ?)''',
        (employee_id, spare_part_id, quantity, photo_path, class_name, shift_name)
    )

    # Fetch the just-inserted row to get created_at
    row = db.execute(
        'SELECT * FROM requisitions WHERE id = ?',
        (cursor.lastrowid,)
    ).fetchone()

    return _row_to_dict(row)


def find_by_id(pk, db):
    """Find a requisition by its primary key id.

    Args:
        pk: Integer primary key.
        db: A sqlite3 connection with row_factory set.

    Returns:
        A dict with keys: id, employee_id, spare_part_id, quantity,
        photo_path, class_name, shift_name, created_at.
        Returns None if not found.
    """
    row = db.execute(
        'SELECT * FROM requisitions WHERE id = ?',
        (pk,)
    ).fetchone()

    if row is None:
        return None

    return _row_to_dict(row)


def _row_to_dict(row):
    """Convert a sqlite3.Row to a dict."""
    return {
        'id': row['id'],
        'employee_id': row['employee_id'],
        'spare_part_id': row['spare_part_id'],
        'quantity': row['quantity'],
        'photo_path': row['photo_path'],
        'class_name': row['class_name'],
        'shift_name': row['shift_name'],
        'created_at': row['created_at'],
    }


def list_requisitions(filters, page, per_page, db):
    """Return paginated requisition records with employee and spare part joins.

    Args:
        filters: Dict with optional keys: start_date, end_date,
                 employee_id, category.
        page: 1-based page number.
        per_page: Number of records per page.
        db: A sqlite3 connection with row_factory set.

    Returns:
        A list of dicts with keys: id, employee_id (int FK), emp_code,
        employee_name, spare_part_id, model_name, category, quantity,
        photo_path, class_name, shift_name, created_at.
    """
    conditions = []
    params = []

    if 'start_date' in filters:
        conditions.append("date(r.created_at) >= ?")
        params.append(filters['start_date'])

    if 'end_date' in filters:
        conditions.append("date(r.created_at) <= ?")
        params.append(filters['end_date'])

    if 'employee_id' in filters:
        conditions.append("e.employee_id = ?")
        params.append(filters['employee_id'])

    if 'category' in filters:
        conditions.append("sp.category = ?")
        params.append(filters['category'])

    where_clause = ''
    if conditions:
        where_clause = 'WHERE ' + ' AND '.join(conditions)

    offset = (page - 1) * per_page

    query = f'''
        SELECT r.id, r.employee_id, r.spare_part_id, r.quantity,
               r.photo_path, r.class_name, r.shift_name, r.created_at,
               e.name AS employee_name, e.employee_id AS emp_code,
               sp.model_name, sp.category
        FROM requisitions r
        JOIN employees e ON r.employee_id = e.id
        JOIN spare_parts sp ON r.spare_part_id = sp.id
        {where_clause}
        ORDER BY r.created_at DESC
        LIMIT ? OFFSET ?
    '''
    params.extend([per_page, offset])

    rows = db.execute(query, params).fetchall()
    return [
        {
            'id': row['id'],
            'employee_id': row['employee_id'],
            'emp_code': row['emp_code'],
            'employee_name': row['employee_name'],
            'spare_part_id': row['spare_part_id'],
            'model_name': row['model_name'],
            'category': row['category'],
            'quantity': row['quantity'],
            'photo_path': row['photo_path'],
            'class_name': row['class_name'],
            'shift_name': row['shift_name'],
            'created_at': row['created_at'],
        }
        for row in rows
    ]


def create_adjustment(employee_id, spare_part_id, quantity, class_name, shift_name, db):
    """Create an adjustment record (non-photo requisition for stock adjustments).

    Args:
        employee_id: Integer FK to employees table.
        spare_part_id: Integer FK to spare_parts table.
        quantity: Signed integer (+ for increase, - for decrease).
        class_name: String shift class name (e.g. '甲班').
        shift_name: String shift name (e.g. '早班').
        db: A sqlite3 connection with row_factory set.

    Returns:
        A dict with keys: id, employee_id, spare_part_id, quantity, photo_path,
        class_name, shift_name, created_at, action_type ('adjustment').
    """
    cursor = db.execute(
        '''INSERT INTO requisitions
           (employee_id, spare_part_id, quantity, photo_path, class_name, shift_name, action_type)
           VALUES (?, ?, ?, '', ?, ?, 'adjustment')''',
        (employee_id, spare_part_id, quantity, class_name, shift_name)
    )

    row = db.execute(
        'SELECT * FROM requisitions WHERE id = ?',
        (cursor.lastrowid,)
    ).fetchone()

    return {
        'id': row['id'],
        'employee_id': row['employee_id'],
        'spare_part_id': row['spare_part_id'],
        'quantity': row['quantity'],
        'photo_path': row['photo_path'],
        'class_name': row['class_name'],
        'shift_name': row['shift_name'],
        'created_at': row['created_at'],
        'action_type': row['action_type'],
    }


def count_requisitions(filters, db):
    """Return the total count of requisitions matching the given filters.

    Args:
        filters: Dict with optional keys: start_date, end_date,
                 employee_id, category.
        db: A sqlite3 connection with row_factory set.

    Returns:
        Integer count of matching records.
    """
    conditions = []
    params = []

    if 'start_date' in filters:
        conditions.append("date(r.created_at) >= ?")
        params.append(filters['start_date'])

    if 'end_date' in filters:
        conditions.append("date(r.created_at) <= ?")
        params.append(filters['end_date'])

    if 'employee_id' in filters:
        conditions.append("e.employee_id = ?")
        params.append(filters['employee_id'])

    if 'category' in filters:
        conditions.append("sp.category = ?")
        params.append(filters['category'])

    where_clause = ''
    if conditions:
        where_clause = 'WHERE ' + ' AND '.join(conditions)

    query = f'''
        SELECT COUNT(*) AS cnt
        FROM requisitions r
        JOIN employees e ON r.employee_id = e.id
        JOIN spare_parts sp ON r.spare_part_id = sp.id
        {where_clause}
    '''

    row = db.execute(query, params).fetchone()
    return row['cnt']

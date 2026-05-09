def find_by_employee_id(employee_id, db):
    """Find an employee by their employee_id (5-digit string).

    Returns a dict with keys: id, employee_id, name, role.
    Returns None if not found.
    """
    row = db.execute(
        'SELECT * FROM employees WHERE employee_id = ?',
        (employee_id,)
    ).fetchone()

    if row is None:
        return None

    return {
        'id': row['id'],
        'employee_id': row['employee_id'],
        'name': row['name'],
        'role': row['role'],
    }


def find_by_id(pk, db):
    """Find an employee by their primary key id (integer).

    Returns a dict with keys: id, employee_id, name, role.
    Returns None if not found.
    """
    row = db.execute(
        'SELECT * FROM employees WHERE id = ?',
        (pk,)
    ).fetchone()

    if row is None:
        return None

    return {
        'id': row['id'],
        'employee_id': row['employee_id'],
        'name': row['name'],
        'role': row['role'],
    }

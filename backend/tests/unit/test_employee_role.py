"""Tests for employee role support in DAO and auth API responses.

Covers:
- find_by_employee_id returns role field
- find_by_id returns role field
- /api/login response includes role field
- /api/me response includes role field
"""
import json


def test_find_by_employee_id_returns_role(db):
    """find_by_employee_id returns dict with role key."""
    db.execute(
        "INSERT INTO employees (employee_id, name, role) VALUES (?, ?, ?)",
        ('10001', '张三', 'admin')
    )
    db.commit()

    from models.employee import find_by_employee_id
    emp = find_by_employee_id('10001', db)
    assert emp is not None
    assert 'role' in emp
    assert emp['role'] == 'admin'


def test_find_by_employee_id_operator_role(db):
    """find_by_employee_id returns 'operator' for non-admin employees."""
    db.execute(
        "INSERT INTO employees (employee_id, name) VALUES (?, ?)",
        ('10002', '李四')
    )
    db.commit()

    from models.employee import find_by_employee_id
    emp = find_by_employee_id('10002', db)
    assert emp is not None
    assert emp['role'] == 'operator'


def test_find_by_id_returns_role(db):
    """find_by_id returns dict with role key."""
    db.execute(
        "INSERT INTO employees (employee_id, name, role) VALUES (?, ?, ?)",
        ('10001', '张三', 'admin')
    )
    db.commit()

    from models.employee import find_by_id
    emp = find_by_id(1, db)
    assert emp is not None
    assert 'role' in emp
    assert emp['role'] == 'admin'


def test_login_response_includes_role(client, seed_db):
    """POST /api/login response includes role in employee object."""
    response = client.post('/api/login',
                           data=json.dumps({'employee_id': '10001'}),
                           content_type='application/json')
    assert response.status_code == 200
    data = response.get_json()
    assert 'role' in data['employee']
    # seed_db uses INSERT without role, so default 'operator' is expected
    assert data['employee']['role'] == 'operator'


def test_me_response_includes_role(client, seed_db):
    """GET /api/me response includes role in employee object after login."""
    # Login first
    client.post('/api/login',
                data=json.dumps({'employee_id': '10001'}),
                content_type='application/json')

    response = client.get('/api/me')
    assert response.status_code == 200
    data = response.get_json()
    assert 'role' in data['employee']
    assert data['employee']['role'] == 'operator'

"""Tests for authentication API routes.

Covers login, logout, and current-user endpoints.
All tests use the seed_db fixture which inserts 3 employees:
  - 10001: 张三
  - 10002: 李四
  - 10003: 王五
"""
import json


def test_login_success(client, seed_db):
    """POST /api/login with valid 5-digit employee_id returns 200 with employee and shift info."""
    response = client.post('/api/login',
                           data=json.dumps({'employee_id': '10001'}),
                           content_type='application/json')
    assert response.status_code == 200
    data = response.get_json()
    assert data['employee']['name'] == '张三'
    assert data['employee']['employee_id'] == '10001'
    assert 'class_name' in data['shift_info']
    assert 'shift_name' in data['shift_info']


def test_login_sets_session(client, seed_db):
    """After successful login, GET /api/me returns 200 (session persists)."""
    response = client.post('/api/login',
                           data=json.dumps({'employee_id': '10001'}),
                           content_type='application/json')
    assert response.status_code == 200

    # Session should persist across requests
    response = client.get('/api/me')
    assert response.status_code == 200
    data = response.get_json()
    assert data['employee']['name'] == '张三'


def test_login_invalid_format_short(client, seed_db):
    """POST /api/login with too-short employee_id returns 400."""
    response = client.post('/api/login',
                           data=json.dumps({'employee_id': '123'}),
                           content_type='application/json')
    assert response.status_code == 400
    data = response.get_json()
    assert '5位' in data['error']


def test_login_invalid_format_letters(client, seed_db):
    """POST /api/login with non-numeric employee_id returns 400."""
    response = client.post('/api/login',
                           data=json.dumps({'employee_id': 'abcde'}),
                           content_type='application/json')
    assert response.status_code == 400


def test_login_not_found(client, seed_db):
    """POST /api/login with non-existent employee_id returns 404."""
    response = client.post('/api/login',
                           data=json.dumps({'employee_id': '99999'}),
                           content_type='application/json')
    assert response.status_code == 404
    data = response.get_json()
    assert '不存在' in data['error']


def test_login_empty_body(client, seed_db):
    """POST /api/login with missing body returns 400."""
    response = client.post('/api/login',
                           data=json.dumps({}),
                           content_type='application/json')
    assert response.status_code == 400


def test_get_current_user_unauthorized(client, seed_db):
    """GET /api/me without login returns 401."""
    response = client.get('/api/me')
    assert response.status_code == 401


def test_logout_clears_session(client, seed_db):
    """After login + logout, GET /api/me returns 401."""
    # Login first
    response = client.post('/api/login',
                           data=json.dumps({'employee_id': '10001'}),
                           content_type='application/json')
    assert response.status_code == 200

    # Logout
    response = client.post('/api/logout')
    assert response.status_code == 200
    data = response.get_json()
    assert data['message'] == '已注销'

    # Session should be cleared
    response = client.get('/api/me')
    assert response.status_code == 401


def test_logout_unauthorized(client, seed_db):
    """POST /api/logout without login returns 401."""
    response = client.post('/api/logout')
    assert response.status_code == 401

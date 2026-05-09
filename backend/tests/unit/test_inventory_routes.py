"""Tests for inventory API routes."""

import pytest


@pytest.fixture()
def auth_client(client, seed_db):
    """Return a test client with a logged-in session."""
    client.post('/api/login', json={'employee_id': '10001'})
    return client


def test_list_inventory(auth_client, seed_spare_parts):
    """GET /api/inventory/ returns 200 with items array."""
    response = auth_client.get('/api/inventory/')

    assert response.status_code == 200
    data = response.get_json()
    assert 'items' in data
    assert len(data['items']) == 3
    # Check first item has all required fields
    item = data['items'][0]
    assert 'id' in item
    assert 'category' in item
    assert 'model_name' in item
    assert 'spec' in item
    assert 'stock_qty' in item
    assert 'safety_stock' in item


def test_list_inventory_requires_auth(client):
    """Unauthenticated GET /api/inventory/ returns 401."""
    response = client.get('/api/inventory/')

    assert response.status_code == 401


def test_update_safety_stock_success(auth_client, seed_spare_parts):
    """PATCH /api/inventory/safety-stock with valid data returns 200 {success: true}."""
    # Get a known spare part id
    list_resp = auth_client.get('/api/inventory/')
    spare_part_id = list_resp.get_json()['items'][0]['id']

    response = auth_client.patch(
        '/api/inventory/safety-stock',
        json={'spare_part_id': spare_part_id, 'safety_stock': 8}
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data == {'success': True}


def test_update_safety_stock_invalid_spare_part_id(auth_client):
    """PATCH with non-integer spare_part_id returns 400."""
    response = auth_client.patch(
        '/api/inventory/safety-stock',
        json={'spare_part_id': 'abc', 'safety_stock': 8}
    )

    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data


def test_update_safety_stock_negative_value(auth_client, seed_spare_parts):
    """PATCH with negative safety_stock returns 400."""
    list_resp = auth_client.get('/api/inventory/')
    spare_part_id = list_resp.get_json()['items'][0]['id']

    response = auth_client.patch(
        '/api/inventory/safety-stock',
        json={'spare_part_id': spare_part_id, 'safety_stock': -1}
    )

    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data


def test_update_safety_stock_not_found(auth_client, seed_spare_parts):
    """PATCH with non-existent spare_part_id returns 404."""
    response = auth_client.patch(
        '/api/inventory/safety-stock',
        json={'spare_part_id': 9999, 'safety_stock': 8}
    )

    assert response.status_code == 404
    data = response.get_json()
    assert 'error' in data


def test_update_safety_stock_empty_body(auth_client):
    """PATCH with no request body returns 400."""
    response = auth_client.patch(
        '/api/inventory/safety-stock',
        content_type='application/json'
    )

    assert response.status_code == 400


# --- INV-04: Stock Adjustment route tests ---

def test_adjust_increase_success(auth_client, seed_spare_parts):
    """POST /api/inventory/adjust with direction=increase returns 200 and new_stock."""
    # Get a known spare part id
    list_resp = auth_client.get('/api/inventory/')
    spare_part_id = list_resp.get_json()['items'][0]['id']  # stock_qty starts at 20

    response = auth_client.post(
        '/api/inventory/adjust',
        json={'spare_part_id': spare_part_id, 'direction': 'increase', 'quantity': 5}
    )

    assert response.status_code == 200
    data = response.get_json()
    assert 'new_stock' in data
    assert 'adjustment_id' in data
    assert data['new_stock'] == 25


def test_adjust_decrease_success(auth_client, seed_spare_parts):
    """POST /api/inventory/adjust with direction=decrease returns 200 and new_stock."""
    list_resp = auth_client.get('/api/inventory/')
    spare_part_id = list_resp.get_json()['items'][0]['id']  # stock_qty starts at 20

    response = auth_client.post(
        '/api/inventory/adjust',
        json={'spare_part_id': spare_part_id, 'direction': 'decrease', 'quantity': 3}
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data['new_stock'] == 17


def test_adjust_invalid_direction(auth_client, seed_spare_parts):
    """POST /api/inventory/adjust with invalid direction returns 400."""
    list_resp = auth_client.get('/api/inventory/')
    spare_part_id = list_resp.get_json()['items'][0]['id']

    response = auth_client.post(
        '/api/inventory/adjust',
        json={'spare_part_id': spare_part_id, 'direction': 'invalid', 'quantity': 5}
    )

    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data


def test_adjust_invalid_quantity_zero(auth_client, seed_spare_parts):
    """POST /api/inventory/adjust with quantity=0 returns 400."""
    list_resp = auth_client.get('/api/inventory/')
    spare_part_id = list_resp.get_json()['items'][0]['id']

    response = auth_client.post(
        '/api/inventory/adjust',
        json={'spare_part_id': spare_part_id, 'direction': 'increase', 'quantity': 0}
    )

    assert response.status_code == 400


def test_adjust_invalid_quantity_negative(auth_client, seed_spare_parts):
    """POST /api/inventory/adjust with negative quantity returns 400."""
    list_resp = auth_client.get('/api/inventory/')
    spare_part_id = list_resp.get_json()['items'][0]['id']

    response = auth_client.post(
        '/api/inventory/adjust',
        json={'spare_part_id': spare_part_id, 'direction': 'increase', 'quantity': -1}
    )

    assert response.status_code == 400


def test_adjust_not_found(auth_client, seed_spare_parts):
    """POST /api/inventory/adjust with non-existent spare_part_id returns 404."""
    response = auth_client.post(
        '/api/inventory/adjust',
        json={'spare_part_id': 9999, 'direction': 'increase', 'quantity': 5}
    )

    assert response.status_code == 404


# --- INV-05: Warning List route tests ---

def test_warnings_paginated(auth_client, seed_spare_parts):
    """GET /api/inventory/warnings returns paginated structure."""
    response = auth_client.get('/api/inventory/warnings?page=1&per_page=5')

    assert response.status_code == 200
    data = response.get_json()
    assert 'warnings' in data
    assert 'total' in data
    assert 'page' in data
    assert 'total_pages' in data


def test_warnings_date_filter(auth_client, seed_spare_parts):
    """GET /api/inventory/warnings with date filters returns filtered results."""
    response = auth_client.get(
        '/api/inventory/warnings?start_date=2026-01-01&end_date=2026-12-31'
    )

    assert response.status_code == 200
    data = response.get_json()
    assert 'warnings' in data
    assert 'total' in data


def test_warnings_requires_auth(client):
    """Unauthenticated GET /api/inventory/warnings returns 401."""
    response = client.get('/api/inventory/warnings')

    assert response.status_code == 401


def test_adjust_requires_auth(client, seed_spare_parts):
    """Unauthenticated POST /api/inventory/adjust returns 401."""
    response = client.post(
        '/api/inventory/adjust',
        json={'spare_part_id': 1, 'direction': 'increase', 'quantity': 5}
    )

    assert response.status_code == 401
"""Tests for requisition API routes."""

import os
from unittest.mock import patch, MagicMock

import numpy as np
import pytest

from models.spare_part import find_by_id


def test_create_requisition_success(app, client, seed_db):
    """POST /api/requisitions/ with valid items returns 201 and deducts stock."""
    # Seed spare parts
    with app.app_context():
        from models.init_db import get_db
        db = get_db()
        db.executemany(
            'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) '
            'VALUES (?, ?, ?, ?, ?)',
            [
                ('切刀类', '上切刀', 'ZL25-01', 20, 5),
                ('切刀类', '下切刀', 'ZL25-02', 15, 5),
            ]
        )
        db.commit()

    # Login first
    client.post('/api/login', json={'employee_id': '10001'})

    # Mock camera
    fake_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    mock_service = MagicMock()
    mock_service.get_frame.return_value = fake_frame

    with patch('services.requisition.get_camera_service', return_value=mock_service):
        response = client.post('/api/requisitions/', json={
            'items': [{'spare_part_id': 1, 'quantity': 2}]
        })

    assert response.status_code == 201
    data = response.get_json()
    assert 'records' in data
    assert 'photo_path' in data
    assert len(data['records']) == 1
    assert data['records'][0]['quantity'] == 2

    # Verify stock deducted
    with app.app_context():
        from models.init_db import get_db
        db = get_db()
        part = find_by_id(1, db)
        assert part['stock_qty'] == 18


def test_create_requisition_insufficient_stock(app, client, seed_db):
    """POST /api/requisitions/ with quantity > stock returns 400."""
    with app.app_context():
        from models.init_db import get_db
        db = get_db()
        db.executemany(
            'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) '
            'VALUES (?, ?, ?, ?, ?)',
            [
                ('切刀类', '上切刀', 'ZL25-01', 20, 5),
            ]
        )
        db.commit()

    client.post('/api/login', json={'employee_id': '10001'})

    response = client.post('/api/requisitions/', json={
        'items': [{'spare_part_id': 1, 'quantity': 999}]
    })

    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data


def test_create_requisition_not_logged_in(client, app):
    """POST /api/requisitions/ without login returns 401."""
    response = client.post('/api/requisitions/', json={
        'items': [{'spare_part_id': 1, 'quantity': 1}]
    })

    assert response.status_code == 401


def test_create_requisition_empty_items(app, client, seed_db):
    """POST /api/requisitions/ with empty items returns 400."""
    client.post('/api/login', json={'employee_id': '10001'})

    response = client.post('/api/requisitions/', json={
        'items': []
    })

    assert response.status_code == 400


# --- GET /api/requisitions/ list tests ---

def test_list_requisitions_endpoint(app, client, seed_requisitions):
    """GET /api/requisitions/ returns 200 with paginated JSON."""
    client.post('/api/login', json={'employee_id': '10001'})

    response = client.get('/api/requisitions/')

    assert response.status_code == 200
    data = response.get_json()
    assert 'records' in data
    assert 'total' in data
    assert 'page' in data
    assert 'per_page' in data
    assert 'total_pages' in data
    assert data['total'] == 10


def test_list_requisitions_with_date_filter(app, client, seed_requisitions):
    """GET /api/requisitions/?start_date=...&end_date=... returns filtered results."""
    client.post('/api/login', json={'employee_id': '10001'})

    response = client.get('/api/requisitions/?start_date=2026-03-28&end_date=2026-03-28')

    assert response.status_code == 200
    data = response.get_json()
    assert data['total'] == 6


def test_list_requisitions_not_logged_in(client):
    """GET /api/requisitions/ without login returns 401."""
    response = client.get('/api/requisitions/')

    assert response.status_code == 401


def test_list_requisitions_pagination(app, client, seed_requisitions):
    """GET /api/requisitions/?page=1&per_page=3 returns paginated results."""
    client.post('/api/login', json={'employee_id': '10001'})

    response = client.get('/api/requisitions/?page=1&per_page=3')

    assert response.status_code == 200
    data = response.get_json()
    assert len(data['records']) == 3
    assert data['total'] == 10
    assert data['total_pages'] == 4
    assert data['page'] == 1
    assert data['per_page'] == 3

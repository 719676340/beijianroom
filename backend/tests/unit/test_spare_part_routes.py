"""Tests for spare parts API routes."""

import pytest


@pytest.fixture()
def auth_client(client, seed_db):
    """Return a test client with a logged-in session."""
    client.post('/api/login', json={'employee_id': '10001'})
    return client


def test_list_by_category_returns_models(auth_client, seed_spare_parts):
    """GET /api/spare-parts/?category=切刀类 returns 200 with 3 models."""
    response = auth_client.get('/api/spare-parts/?category=切刀类')

    assert response.status_code == 200
    data = response.get_json()
    assert 'models' in data
    assert len(data['models']) == 3


def test_list_by_category_missing_param_returns_400(auth_client):
    """GET /api/spare-parts/ without category returns 400."""
    response = auth_client.get('/api/spare-parts/')

    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data


def test_list_by_category_unknown_returns_empty(auth_client, seed_spare_parts):
    """GET /api/spare-parts/?category=不存在 returns 200 with empty models."""
    response = auth_client.get('/api/spare-parts/?category=不存在')

    assert response.status_code == 200
    data = response.get_json()
    assert data['models'] == []


# --- GET /api/spare-parts/categories tests ---

def test_list_categories(auth_client, seed_spare_parts):
    """GET /api/spare-parts/categories returns 200 with category list."""
    response = auth_client.get('/api/spare-parts/categories')

    assert response.status_code == 200
    data = response.get_json()
    assert 'categories' in data
    assert data['categories'] == ['切刀类']


def test_list_categories_not_logged_in(client):
    """GET /api/spare-parts/categories without login returns 401."""
    response = client.get('/api/spare-parts/categories')

    assert response.status_code == 401

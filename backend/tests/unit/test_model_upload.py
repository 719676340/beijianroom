"""Unit tests for model upload API endpoints.

Tests cover:
- POST /api/models/upload requires admin
- POST /api/models/upload validates .pt extension
- GET /api/models/status returns detector info
- POST /api/models/enable requires admin
- POST /api/models/disable requires admin
- POST /api/models/mappings/batch saves mappings

Requires: seed_db fixture with admin employee (employee_id='10001', role='admin')
"""
import io
import json
import os
import tempfile

import pytest


class TestModelUploadRequiresAdmin:
    """Tests for admin permission enforcement on model upload endpoints."""

    def test_upload_requires_admin(self, client, seed_db):
        """POST /api/models/upload without admin returns 401."""
        response = client.post('/api/models/upload')
        assert response.status_code == 401  # Not logged in

        # Login as non-admin
        client.post('/api/login', json={'employee_id': '10001'},
                    content_type='application/json')
        response = client.post('/api/models/upload')
        assert response.status_code == 403

    def test_status_requires_admin(self, client, seed_db):
        """GET /api/models/status without admin returns 403."""
        client.post('/api/login', json={'employee_id': '10001'},
                    content_type='application/json')
        response = client.get('/api/models/status')
        assert response.status_code == 403

    def test_enable_requires_admin(self, client, seed_db):
        """POST /api/models/enable without admin returns 403."""
        client.post('/api/login', json={'employee_id': '10001'},
                    content_type='application/json')
        response = client.post('/api/models/enable')
        assert response.status_code == 403

    def test_disable_requires_admin(self, client, seed_db):
        """POST /api/models/disable without admin returns 403."""
        client.post('/api/login', json={'employee_id': '10001'},
                    content_type='application/json')
        response = client.post('/api/models/disable')
        assert response.status_code == 403

    def test_batch_mapping_requires_admin(self, client, seed_db):
        """POST /api/models/mappings/batch without admin returns 403."""
        client.post('/api/login', json={'employee_id': '10001'},
                    content_type='application/json')
        response = client.post('/api/models/mappings/batch',
                               json={'mappings': []})
        assert response.status_code == 403


class TestModelUploadEndpoint:
    """Tests for POST /api/models/upload endpoint."""

    @pytest.fixture
    def admin_client(self, client, app):
        """Return a test client logged in as admin."""
        ctx = app.app_context()
        ctx.push()
        from models.init_db import get_db
        # Insert admin employee
        db = get_db()
        db.execute(
            'INSERT OR IGNORE INTO employees (employee_id, name, role) VALUES (?, ?, ?)',
            ('99999', 'Admin Test', 'admin')
        )
        db.commit()
        ctx.pop()

        client.post('/api/login', json={'employee_id': '99999'},
                    content_type='application/json')
        return client

    def test_upload_rejects_non_pt_file(self, admin_client):
        """Upload with non-.pt extension returns 400."""
        data = {'file': (io.BytesIO(b'fake content'), 'test.txt')}
        response = admin_client.post(
            '/api/models/upload',
            data=data,
            content_type='multipart/form-data'
        )
        assert response.status_code == 400
        assert 'error' in response.get_json()

    def test_upload_rejects_missing_file(self, admin_client):
        """Upload without file field returns 400."""
        response = admin_client.post('/api/models/upload')
        assert response.status_code == 400
        assert 'error' in response.get_json()

    def test_upload_rejects_empty_filename(self, admin_client):
        """Upload with empty filename returns 400."""
        data = {'file': (io.BytesIO(b'fake'), '')}
        response = admin_client.post(
            '/api/models/upload',
            data=data,
            content_type='multipart/form-data'
        )
        assert response.status_code == 400


class TestDetectorStatusEndpoint:
    """Tests for GET /api/models/status endpoint."""

    @pytest.fixture
    def admin_client(self, client, app):
        ctx = app.app_context()
        ctx.push()
        from models.init_db import get_db
        db = get_db()
        db.execute(
            'INSERT OR IGNORE INTO employees (employee_id, name, role) VALUES (?, ?, ?)',
            ('99999', 'Admin Test', 'admin')
        )
        db.commit()
        ctx.pop()
        client.post('/api/login', json={'employee_id': '99999'},
                    content_type='application/json')
        return client

    def test_status_returns_detector_info(self, admin_client):
        """GET /api/models/status returns detector_type and has_model."""
        response = admin_client.get('/api/models/status')
        assert response.status_code == 200
        data = response.get_json()
        assert 'detector_type' in data
        assert 'has_model' in data
        assert data['detector_type'] in ('mock', 'yolo')
        assert isinstance(data['has_model'], bool)

    def test_status_returns_class_mappings(self, admin_client):
        """GET /api/models/status returns existing class mappings."""
        response = admin_client.get('/api/models/status')
        assert response.status_code == 200
        data = response.get_json()
        assert 'classes' in data
        assert isinstance(data['classes'], list)


class TestBatchMappingEndpoint:
    """Tests for POST /api/models/mappings/batch endpoint."""

    @pytest.fixture
    def admin_client(self, client, app):
        ctx = app.app_context()
        ctx.push()
        from models.init_db import get_db
        db = get_db()
        db.execute(
            'INSERT OR IGNORE INTO employees (employee_id, name, role) VALUES (?, ?, ?)',
            ('99999', 'Admin Test', 'admin')
        )
        db.commit()
        ctx.pop()
        client.post('/api/login', json={'employee_id': '99999'},
                    content_type='application/json')
        return client

    def test_batch_save_mappings(self, admin_client):
        """POST /api/models/mappings/batch saves mappings to DB."""
        mappings = [
            {'yolo_class_id': 100, 'category_name': '测试类A'},
            {'yolo_class_id': 101, 'category_name': '测试类B'},
        ]
        response = admin_client.post(
            '/api/models/mappings/batch',
            json={'mappings': mappings},
            content_type='application/json'
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['saved_count'] == 2

    def test_batch_save_validates_format(self, admin_client):
        """POST with invalid format returns 400."""
        response = admin_client.post(
            '/api/models/mappings/batch',
            json={'not_mappings': []},
            content_type='application/json'
        )
        assert response.status_code == 400

    def test_batch_save_ignores_invalid_entries(self, admin_client):
        """POST with mixed valid/invalid entries saves only valid."""
        mappings = [
            {'yolo_class_id': 200, 'category_name': '测试类C'},
            {'yolo_class_id': 'not_int', 'category_name': '测试类'},  # Invalid: not int
            {'yolo_class_id': 201, 'category_name': ''},  # Invalid: empty name
        ]
        response = admin_client.post(
            '/api/models/mappings/batch',
            json={'mappings': mappings},
            content_type='application/json'
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['saved_count'] == 1  # Only first is valid


class TestEnableDisableEndpoints:
    """Tests for POST /api/models/enable and /api/models/disable."""

    @pytest.fixture
    def admin_client(self, client, app):
        ctx = app.app_context()
        ctx.push()
        from models.init_db import get_db
        db = get_db()
        db.execute(
            'INSERT OR IGNORE INTO employees (employee_id, name, role) VALUES (?, ?, ?)',
            ('99999', 'Admin Test', 'admin')
        )
        db.commit()
        ctx.pop()
        client.post('/api/login', json={'employee_id': '99999'},
                    content_type='application/json')
        return client

    def test_enable_without_model_returns_error(self, admin_client):
        """POST /api/models/enable without uploaded model returns 400."""
        response = admin_client.post('/api/models/enable')
        assert response.status_code == 400
        assert 'error' in response.get_json()

    def test_disable_returns_success(self, admin_client):
        """POST /api/models/disable returns success."""
        response = admin_client.post('/api/models/disable')
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert 'message' in data

    def test_status_reflects_disable(self, admin_client):
        """After disable, status shows mock detector."""
        admin_client.post('/api/models/disable')
        response = admin_client.get('/api/models/status')
        assert response.status_code == 200
        data = response.get_json()
        assert data['detector_type'] == 'mock'

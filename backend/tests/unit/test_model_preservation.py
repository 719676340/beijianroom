"""Test that spare parts are preserved across batch_save when categories match."""
import pytest


@pytest.fixture()
def seeded_db(app, seed_db):
    """Add role column, mappings and spare parts on top of seed_db employees."""
    from models.init_db import get_db
    db = get_db()
    # Add role column if not exists (test schema doesn't have it)
    try:
        db.execute("ALTER TABLE employees ADD COLUMN role TEXT NOT NULL DEFAULT 'operator'")
    except Exception:
        pass  # Column already exists
    # Make employee 10001 an admin
    db.execute("UPDATE employees SET role = 'admin' WHERE employee_id = '10001'")
    # Seed mappings
    db.execute("INSERT INTO yolo_class_mappings (yolo_class_id, category_name) VALUES (0, '切刀类')")
    db.execute("INSERT INTO yolo_class_mappings (yolo_class_id, category_name) VALUES (1, '吸嘴类')")
    # Seed spare parts
    db.execute("INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) VALUES ('切刀类', '上切刀', 'S1', 10, 5)")
    db.execute("INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) VALUES ('吸嘴类', '大吸嘴', 'S2', 20, 8)")
    db.execute("INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) VALUES ('轴承类', '6205', 'S3', 15, 3)")
    db.commit()
    return db


def test_batch_save_preserves_matching_categories(client, app, seeded_db):
    """Spare parts in categories that remain mapped should survive batch_save."""
    # Login as admin (employee 10001 from seed_db)
    client.post('/api/login', json={'employee_id': '10001'})

    # Batch save with only '切刀类' and '传感器类' (removes '吸嘴类', orphans '轴承类')
    resp = client.post('/api/models/mappings/batch', json={
        'mappings': [
            {'yolo_class_id': 0, 'category_name': '切刀类'},
            {'yolo_class_id': 5, 'category_name': '传感器类'},
        ]
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['success'] is True

    # Check spare parts: '切刀类' survives, '吸嘴类' and '轴承类' deleted
    with app.app_context():
        from models.init_db import get_db
        db = get_db()
        parts = db.execute('SELECT category, model_name FROM spare_parts ORDER BY category').fetchall()
        result = [dict(p) for p in parts]
        assert len(result) == 1
        assert result[0]['category'] == '切刀类'
        assert result[0]['model_name'] == '上切刀'


def test_batch_save_keeps_all_when_all_match(client, app, seeded_db):
    """All spare parts survive when all their categories remain mapped."""
    client.post('/api/login', json={'employee_id': '10001'})

    # Re-map with same categories plus a new one
    resp = client.post('/api/models/mappings/batch', json={
        'mappings': [
            {'yolo_class_id': 0, 'category_name': '切刀类'},
            {'yolo_class_id': 1, 'category_name': '吸嘴类'},
            {'yolo_class_id': 2, 'category_name': '传感器类'},
        ]
    })
    assert resp.status_code == 200

    with app.app_context():
        from models.init_db import get_db
        db = get_db()
        parts = db.execute('SELECT category, model_name FROM spare_parts ORDER BY category, model_name').fetchall()
        result = [dict(p) for p in parts]
        # '切刀类' and '吸嘴类' survive, '轴承类' is deleted
        assert len(result) == 2
        assert result[0]['category'] == '切刀类'
        assert result[1]['category'] == '吸嘴类'

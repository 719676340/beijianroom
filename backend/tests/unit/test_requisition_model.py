"""Tests for requisition DAO and spare_part deduct_stock functions."""

from models.spare_part import find_by_id, deduct_stock, find_all_categories
from models.requisition import (
    create_requisition, find_by_id as find_requisition_by_id,
    list_requisitions, count_requisitions,
)


def test_deduct_stock_success(app):
    """deduct_stock reduces stock_qty and returns rowcount 1."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    db = get_db()

    # Insert a spare part with stock_qty=20
    db.execute(
        'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) '
        'VALUES (?, ?, ?, ?, ?)',
        ('切刀类', '上切刀', 'ZL25-01', 20, 5)
    )
    db.commit()

    rowcount = deduct_stock(1, 5, db)

    assert rowcount == 1
    part = find_by_id(1, db)
    assert part['stock_qty'] == 15
    ctx.pop()


def test_deduct_stock_insufficient(app):
    """deduct_stock with insufficient stock returns rowcount 0, stock unchanged."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    db = get_db()

    # Insert a spare part with stock_qty=3
    db.execute(
        'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) '
        'VALUES (?, ?, ?, ?, ?)',
        ('切刀类', '上切刀', 'ZL25-01', 3, 5)
    )
    db.commit()

    rowcount = deduct_stock(1, 5, db)

    assert rowcount == 0
    part = find_by_id(1, db)
    assert part['stock_qty'] == 3
    ctx.pop()


def test_create_requisition(app):
    """create_requisition inserts record and returns dict with all fields."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    db = get_db()

    # Insert employee and spare part
    db.execute(
        'INSERT INTO employees (employee_id, name) VALUES (?, ?)',
        ('10001', '张三')
    )
    db.execute(
        'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) '
        'VALUES (?, ?, ?, ?, ?)',
        ('切刀类', '上切刀', 'ZL25-01', 20, 5)
    )
    db.commit()

    result = create_requisition(
        employee_id=1,
        spare_part_id=1,
        quantity=3,
        photo_path='test.jpg',
        class_name='甲班',
        shift_name='早班',
        db=db
    )

    assert result is not None
    assert result['id'] == 1
    assert result['employee_id'] == 1
    assert result['spare_part_id'] == 1
    assert result['quantity'] == 3
    assert result['photo_path'] == 'test.jpg'
    assert result['class_name'] == '甲班'
    assert result['shift_name'] == '早班'
    assert result['created_at'] is not None
    ctx.pop()


def test_find_by_id_returns_requisition(app):
    """find_by_id returns the complete requisition record."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    db = get_db()

    # Insert employee and spare part
    db.execute(
        'INSERT INTO employees (employee_id, name) VALUES (?, ?)',
        ('10001', '张三')
    )
    db.execute(
        'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) '
        'VALUES (?, ?, ?, ?, ?)',
        ('切刀类', '上切刀', 'ZL25-01', 20, 5)
    )
    db.commit()

    created = create_requisition(
        employee_id=1,
        spare_part_id=1,
        quantity=3,
        photo_path='test.jpg',
        class_name='甲班',
        shift_name='早班',
        db=db
    )

    result = find_requisition_by_id(created['id'], db)

    assert result is not None
    assert result['id'] == created['id']
    assert result['employee_id'] == 1
    assert result['spare_part_id'] == 1
    assert result['quantity'] == 3
    assert result['photo_path'] == 'test.jpg'
    assert result['class_name'] == '甲班'
    assert result['shift_name'] == '早班'
    assert result['created_at'] is not None
    ctx.pop()


def test_find_by_id_not_found(app):
    """find_by_id returns None for non-existent requisition."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    db = get_db()

    result = find_requisition_by_id(999, db)

    assert result is None
    ctx.pop()


# --- list_requisitions / count_requisitions / find_all_categories tests ---

def test_list_requisitions_no_filters(app, seed_requisitions):
    """list_requisitions with no filters returns all records ordered by created_at DESC."""
    results = list_requisitions({}, 1, 50, seed_requisitions)
    assert len(results) == 10
    # Most recent first
    assert str(results[0]['created_at']) > str(results[-1]['created_at'])


def test_list_requisitions_start_date_filter(app, seed_requisitions):
    """list_requisitions filters records on or after start_date."""
    results = list_requisitions({'start_date': '2026-03-29'}, 1, 50, seed_requisitions)
    assert len(results) == 4
    for r in results:
        assert '2026-03-29' in str(r['created_at'])


def test_list_requisitions_end_date_filter(app, seed_requisitions):
    """list_requisitions filters records on or before end_date."""
    results = list_requisitions({'end_date': '2026-03-28'}, 1, 50, seed_requisitions)
    assert len(results) == 6
    for r in results:
        assert '2026-03-28' in str(r['created_at'])


def test_list_requisitions_employee_id_filter(app, seed_requisitions):
    """list_requisitions filters by employee_id (the 5-digit string) via JOIN."""
    results = list_requisitions({'employee_id': '10001'}, 1, 50, seed_requisitions)
    assert len(results) == 4
    for r in results:
        assert r['emp_code'] == '10001'
        assert r['employee_name'] == '张三'


def test_list_requisitions_category_filter(app, seed_requisitions):
    """list_requisitions filters by spare part category via JOIN."""
    results = list_requisitions({'category': '切刀类'}, 1, 50, seed_requisitions)
    assert len(results) == 4  # spare_part_id 1 or 4
    for r in results:
        assert r['category'] == '切刀类'


def test_list_requisitions_combined_filters(app, seed_requisitions):
    """list_requisitions with combined filters uses AND logic."""
    results = list_requisitions(
        {'employee_id': '10001', 'start_date': '2026-03-29'},
        1, 50, seed_requisitions
    )
    assert len(results) == 2  # 张三 on 2026-03-29
    for r in results:
        assert r['emp_code'] == '10001'
        assert '2026-03-29' in str(r['created_at'])


def test_list_requisitions_pagination(app, seed_requisitions):
    """list_requisitions pagination returns correct page."""
    page1 = list_requisitions({}, 1, 3, seed_requisitions)
    page2 = list_requisitions({}, 2, 3, seed_requisitions)
    assert len(page1) == 3
    assert len(page2) == 3
    # Ensure no overlap
    ids_p1 = {r['id'] for r in page1}
    ids_p2 = {r['id'] for r in page2}
    assert ids_p1.isdisjoint(ids_p2)


def test_list_requisitions_joined_fields(app, seed_requisitions):
    """list_requisitions returns joined employee and spare part fields."""
    results = list_requisitions({}, 1, 1, seed_requisitions)
    assert len(results) == 1
    r = results[0]
    assert 'employee_name' in r
    assert 'emp_code' in r
    assert 'model_name' in r
    assert 'category' in r


def test_count_requisitions_no_filters(app, seed_requisitions):
    """count_requisitions returns total record count."""
    total = count_requisitions({}, seed_requisitions)
    assert total == 10


def test_count_requisitions_with_filters(app, seed_requisitions):
    """count_requisitions returns matching count with filters."""
    total = count_requisitions({'employee_id': '10002'}, seed_requisitions)
    assert total == 3


def test_count_requisitions_combined_filters(app, seed_requisitions):
    """count_requisitions returns matching count with combined filters."""
    total = count_requisitions(
        {'category': '吸嘴类', 'start_date': '2026-03-28', 'end_date': '2026-03-28'},
        seed_requisitions
    )
    # spare_part_id 2 (大吸嘴) or 5 (小吸嘴) on 2026-03-28 only
    assert total == 2


def test_find_all_categories(app, seed_requisitions):
    """find_all_categories returns distinct categories ordered alphabetically."""
    categories = find_all_categories(seed_requisitions)
    assert categories == ['切刀类', '吸嘴类', '轴承类']


def test_find_all_categories_empty(app):
    """find_all_categories returns empty list when no spare parts exist."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    db = get_db()

    categories = find_all_categories(db)
    assert categories == []
    ctx.pop()

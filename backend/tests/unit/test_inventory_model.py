"""Tests for inventory model functions (list_all_inventory, update_safety_stock, adjust_stock)."""
import os
import sqlite3

from models.spare_part import list_all_inventory, update_safety_stock, adjust_stock
from models.requisition import create_adjustment
from models.inventory import list_warnings


def test_list_all_inventory_returns_all_parts(seed_spare_parts):
    """list_all_inventory returns all seeded parts with correct fields."""
    results = list_all_inventory(seed_spare_parts)

    assert len(results) == 3

    first = results[0]
    assert 'id' in first
    assert first['category'] == '切刀类'
    assert first['model_name'] == '上切刀'
    assert first['spec'] == 'ZL25-01'
    assert first['stock_qty'] == 20
    assert first['safety_stock'] == 5


def test_list_all_inventory_empty(db):
    """list_all_inventory returns empty list when no parts exist."""
    # db fixture has the schema but no spare_parts data
    results = list_all_inventory(db)
    assert results == []


def test_update_safety_stock_success(seed_spare_parts):
    """update_safety_stock returns rowcount=1 and updates value in DB."""
    # Get the first part's id
    parts = list_all_inventory(seed_spare_parts)
    known_id = parts[0]['id']

    rowcount = update_safety_stock(known_id, 10, seed_spare_parts)

    assert rowcount == 1

    # Verify the value was actually updated
    updated = list_all_inventory(seed_spare_parts)
    part = next(p for p in updated if p['id'] == known_id)
    assert part['safety_stock'] == 10


def test_update_safety_stock_not_found(seed_spare_parts):
    """update_safety_stock returns rowcount=0 when part ID does not exist."""
    rowcount = update_safety_stock(9999, 8, seed_spare_parts)

    assert rowcount == 0


def test_update_safety_stock_zero_allowed(seed_spare_parts):
    """update_safety_stock accepts 0 as a valid safety stock value."""
    parts = list_all_inventory(seed_spare_parts)
    known_id = parts[0]['id']

    rowcount = update_safety_stock(known_id, 0, seed_spare_parts)

    assert rowcount == 1
    updated = list_all_inventory(seed_spare_parts)
    part = next(p for p in updated if p['id'] == known_id)
    assert part['safety_stock'] == 0


# --- INV-04: adjust_stock tests ---

def test_adjust_stock_increase(seed_spare_parts):
    """adjust_stock with positive delta increases stock_qty."""
    parts = list_all_inventory(seed_spare_parts)
    known_id = parts[0]['id']  # stock_qty starts at 20

    result = adjust_stock(known_id, 5, seed_spare_parts)

    assert result['rowcount'] == 1
    assert result['old_stock'] == 20
    assert result['new_stock'] == 25


def test_adjust_stock_decrease(seed_spare_parts):
    """adjust_stock with negative delta decreases stock_qty."""
    parts = list_all_inventory(seed_spare_parts)
    known_id = parts[0]['id']  # stock_qty starts at 20

    result = adjust_stock(known_id, -3, seed_spare_parts)

    assert result['rowcount'] == 1
    assert result['old_stock'] == 20
    assert result['new_stock'] == 17


def test_adjust_stock_not_found(seed_spare_parts):
    """adjust_stock returns rowcount=0 when part ID does not exist."""
    result = adjust_stock(9999, 5, seed_spare_parts)

    assert result['rowcount'] == 0
    assert result['new_stock'] is None


# --- INV-04: create_adjustment tests ---

def test_create_adjustment(seed_db, seed_spare_parts):
    """create_adjustment creates a record with action_type='adjustment' and signed quantity."""
    # seed_db has employee id=1 (employee_id='10001'), seed_spare_parts has parts
    parts = list_all_inventory(seed_spare_parts)
    spare_part_id = parts[0]['id']

    result = create_adjustment(
        employee_id=1,
        spare_part_id=spare_part_id,
        quantity=-5,
        class_name='甲班',
        shift_name='早班',
        db=seed_db
    )

    assert result['action_type'] == 'adjustment'
    assert result['quantity'] == -5
    assert result['photo_path'] == ''
    assert result['spare_part_id'] == spare_part_id


# --- INV-05: list_warnings pagination tests ---

def test_list_warnings_pagination(app, seed_spare_parts):
    """list_warnings returns correct page with total and total_pages."""
    # Reuse the db from seed_spare_parts fixture (which already has app context)
    db = seed_spare_parts

    # Create 25 warnings
    for i in range(25):
        db.execute(
            '''INSERT INTO low_stock_warnings
               (spare_part_id, model_name, category, stock_qty, safety_stock, created_at)
               VALUES (?, ?, ?, ?, ?, ?)''',
            (1, '上切刀', '切刀类', 2, 5, f'2026-03-{(i % 28) + 1:02d} 10:00:00')
        )
    db.commit()

    result = list_warnings(db, page=2, per_page=10)

    assert result['page'] == 2
    assert len(result['warnings']) == 10
    assert result['total'] == 25
    assert result['total_pages'] == 3


def test_list_warnings_date_filter(app, seed_spare_parts):
    """list_warnings filters by start_date and end_date."""
    # Reuse the db from seed_spare_parts fixture
    db = seed_spare_parts

    # Create warnings on different dates
    db.execute(
        '''INSERT INTO low_stock_warnings
           (spare_part_id, model_name, category, stock_qty, safety_stock, created_at)
           VALUES (?, ?, ?, ?, ?, ?)''',
        (1, '上切刀', '切刀类', 2, 5, '2026-03-01 10:00:00')
    )
    db.execute(
        '''INSERT INTO low_stock_warnings
           (spare_part_id, model_name, category, stock_qty, safety_stock, created_at)
           VALUES (?, ?, ?, ?, ?, ?)''',
        (1, '上切刀', '切刀类', 2, 5, '2026-03-15 10:00:00')
    )
    db.execute(
        '''INSERT INTO low_stock_warnings
           (spare_part_id, model_name, category, stock_qty, safety_stock, created_at)
           VALUES (?, ?, ?, ?, ?, ?)''',
        (1, '上切刀', '切刀类', 2, 5, '2026-03-30 10:00:00')
    )
    db.commit()

    result = list_warnings(db, start_date='2026-03-10', end_date='2026-03-20')

    assert result['total'] == 1
    assert len(result['warnings']) == 1
    # created_at is a datetime object when PARSE_DECLTYPES is set
    warning_date = result['warnings'][0]['created_at']
    assert warning_date.year == 2026 and warning_date.month == 3 and warning_date.day == 15
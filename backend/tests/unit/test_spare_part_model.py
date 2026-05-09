"""Tests for spare part DAO functions."""

from models.spare_part import find_by_category, find_by_id


def test_find_by_category_returns_models_for_valid_category(seed_spare_parts):
    """find_by_category returns 3 models for '切刀类' with correct fields."""
    results = find_by_category('切刀类', seed_spare_parts)

    assert len(results) == 3

    # Check first model has all expected fields
    first = results[0]
    assert first['category'] == '切刀类'
    assert first['model_name'] == '上切刀'
    assert first['spec'] == 'ZL25-01'
    assert first['stock_qty'] == 20
    assert first['safety_stock'] == 5
    assert 'id' in first


def test_find_by_category_returns_empty_for_unknown_category(seed_spare_parts):
    """find_by_category returns empty list for unknown category."""
    results = find_by_category('不存在类', seed_spare_parts)

    assert results == []


def test_find_by_id_returns_correct_model(seed_spare_parts):
    """find_by_id returns correct model dict for valid id."""
    # First get a known id via find_by_category
    models = find_by_category('切刀类', seed_spare_parts)
    known_id = models[0]['id']

    result = find_by_id(known_id, seed_spare_parts)

    assert result is not None
    assert result['id'] == known_id
    assert result['category'] == '切刀类'
    assert result['model_name'] == '上切刀'
    assert result['spec'] == 'ZL25-01'
    assert result['stock_qty'] == 20
    assert result['safety_stock'] == 5


def test_find_by_id_returns_none_for_nonexistent_id(seed_spare_parts):
    """find_by_id returns None for non-existent id."""
    result = find_by_id(9999, seed_spare_parts)

    assert result is None

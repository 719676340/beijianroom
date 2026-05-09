"""Spare parts API routes.

Provides endpoint for fetching spare part models by category,
and endpoint for listing all distinct categories.
Used by the frontend SelectionPanel when detection identifies a category.
"""
from flask import Blueprint, request, jsonify

from models.spare_part import find_by_category, find_all_categories, find_by_id
from models.spare_part import create_spare_part as dao_create_spare_part
from models.spare_part import update_spare_part as dao_update_spare_part
from models.spare_part import delete_spare_part as dao_delete_spare_part
from models.spare_part import list_all_inventory as dao_list_all
from models.init_db import get_db
from routes.auth import login_required

spare_part_bp = Blueprint('spare_part', __name__, url_prefix='/api/spare-parts')


@spare_part_bp.route('/categories', methods=['GET'])
@login_required
def list_categories():
    """Return all distinct spare part categories.

    Returns:
        200: {'categories': ['切刀类', '吸嘴类', ...]}
        401: if not logged in (handled by @login_required)
    """
    categories = find_all_categories(get_db())
    return jsonify({'categories': categories})


@spare_part_bp.route('/all', methods=['GET'])
@login_required
def list_all():
    """Return all spare part models regardless of category.

    Returns:
        200: {'models': [{id, category, model_name, spec, stock_qty, safety_stock}, ...]}
    """
    models = dao_list_all(get_db())
    return jsonify({'models': models})


@spare_part_bp.route('/', methods=['GET'])
@login_required
def list_by_category():
    """Return spare part models for a given category.

    Query params:
        category: The spare part category name (e.g. '切刀类').

    Returns:
        200: {'models': [...]}
        400: {'error': '请指定备件大类'} if category is missing/empty.
    """
    category = request.args.get('category', '').strip()

    if not category:
        return jsonify({'error': '请指定备件大类'}), 400

    models = find_by_category(category, get_db())
    return jsonify({'models': models})


@spare_part_bp.route('/', methods=['POST'])
@login_required
def create_spare_part():
    """Create a new spare part model.

    Request body:
        {
            "category": "切刀类",
            "model_name": "型号A",
            "spec": "规格描述",
            "stock_qty": 10,
            "safety_stock": 5
        }

    Returns:
        201: {'id': int, ...}
        400: {'error': '...'} if validation fails
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': '请求格式错误'}), 400

    category = (data.get('category') or '').strip()
    model_name = (data.get('model_name') or '').strip()
    spec = (data.get('spec') or '').strip()
    stock_qty = data.get('stock_qty')
    safety_stock = data.get('safety_stock')

    if not category:
        return jsonify({'error': '请选择备件大类'}), 400
    if not model_name:
        return jsonify({'error': '请输入型号名称'}), 400
    if not isinstance(stock_qty, int) or stock_qty < 0:
        return jsonify({'error': '库存必须为非负整数'}), 400
    if not isinstance(safety_stock, int) or safety_stock < 0:
        return jsonify({'error': '安全水位必须为非负整数'}), 400

    new_id = dao_create_spare_part(category, model_name, spec, stock_qty, safety_stock, get_db())
    get_db().commit()

    return jsonify(find_by_id(new_id, get_db())), 201


@spare_part_bp.route('/<int:pk>', methods=['PATCH'])
@login_required
def update_spare_part(pk):
    """Update an existing spare part model.

    Request body:
        {
            "model_name": "新型号",
            "spec": "新规格",
            "stock_qty": 20,
            "safety_stock": 5
        }

    Returns:
        200: {'success': true}
        400: {'error': '...'} if validation fails
        404: {'error': '备件不存在'} if not found
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': '请求格式错误'}), 400

    model_name = (data.get('model_name') or '').strip()
    spec = (data.get('spec') or '').strip()
    stock_qty = data.get('stock_qty')
    safety_stock = data.get('safety_stock')

    if model_name == '':
        return jsonify({'error': '型号名称不能为空'}), 400
    if not isinstance(stock_qty, int) or stock_qty < 0:
        return jsonify({'error': '库存必须为非负整数'}), 400
    if not isinstance(safety_stock, int) or safety_stock < 0:
        return jsonify({'error': '安全水位必须为非负整数'}), 400

    rowcount = dao_update_spare_part(pk, model_name, spec, stock_qty, safety_stock, get_db())
    if rowcount == 0:
        return jsonify({'error': '备件不存在'}), 404
    get_db().commit()
    return jsonify({'success': True})


@spare_part_bp.route('/<int:pk>', methods=['DELETE'])
@login_required
def delete_spare_part(pk):
    """Delete a spare part model by id.

    Returns:
        200: {'success': true}
        404: {'error': '备件不存在'} if not found
    """
    rowcount = dao_delete_spare_part(pk, get_db())
    if rowcount == 0:
        return jsonify({'error': '备件不存在'}), 404
    get_db().commit()
    return jsonify({'success': True})

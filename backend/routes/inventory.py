"""Inventory management API routes.

Provides endpoints for listing all inventory with stock levels,
updating safety stock values, stock adjustment, and low-stock warnings.
"""
from flask import Blueprint, request, jsonify, session

from models.init_db import get_db
from models.spare_part import list_all_inventory, update_safety_stock, adjust_stock, find_by_id as find_spare_part_by_id
from models.inventory import create_warning, list_warnings
from models.requisition import create_adjustment
from routes.auth import login_required
from services.shift_schedule import get_shift_info

inventory_bp = Blueprint('inventory', __name__, url_prefix='/api/inventory')


@inventory_bp.route('/', methods=['GET'])
@login_required
def list_inventory():
    """Return all spare parts with current stock and safety levels.

    Returns:
        200: {'items': [...]}
        401: if not logged in (handled by @login_required)
    """
    items = list_all_inventory(get_db())
    return jsonify({'items': items})


@inventory_bp.route('/safety-stock', methods=['PATCH'])
@login_required
def patch_safety_stock():
    """Update safety stock for a single spare part.

    Request body:
        {"spare_part_id": 1, "safety_stock": 8}

    Returns:
        200: {'success': true}
        400: {'error': '...'} if validation fails or spare_part_id not found
        401: if not logged in (handled by @login_required)
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': '请求体不能为空'}), 400

    spare_part_id = data.get('spare_part_id')
    safety_stock = data.get('safety_stock')

    if not isinstance(spare_part_id, int):
        return jsonify({'error': 'spare_part_id必须为整数'}), 400
    if not isinstance(safety_stock, int) or safety_stock < 0:
        return jsonify({'error': 'safety_stock必须为非负整数'}), 400

    db = get_db()
    rowcount = update_safety_stock(spare_part_id, safety_stock, db)
    if rowcount == 0:
        return jsonify({'error': '备件不存在'}), 404

    db.commit()
    return jsonify({'success': True})


# --- INV-04: Stock Adjustment ---

@inventory_bp.route('/adjust', methods=['POST'])
@login_required
def adjust_inventory():
    """Manually adjust stock (increase or decrease).

    Request body:
        {"spare_part_id": 1, "direction": "increase"|"decrease", "quantity": 5}

    Returns:
        200: {'new_stock': number, 'adjustment_id': number}
        400: {'error': '...'} if validation fails
        401: if not logged in (handled by @login_required)
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': '请求体不能为空'}), 400

    spare_part_id = data.get('spare_part_id')
    direction = data.get('direction')
    quantity = data.get('quantity')

    if not isinstance(spare_part_id, int):
        return jsonify({'error': 'spare_part_id必须为整数'}), 400
    if direction not in ('increase', 'decrease'):
        return jsonify({'error': 'direction必须为increase或decrease'}), 400
    if not isinstance(quantity, int) or quantity <= 0:
        return jsonify({'error': 'quantity必须为正整数'}), 400

    # Determine signed delta
    delta = quantity if direction == 'increase' else -quantity

    db = get_db()

    # Get shift info for the adjustment record
    class_name, shift_name = get_shift_info()

    # Perform atomic stock adjustment
    result = adjust_stock(spare_part_id, delta, db)
    if result['rowcount'] == 0:
        db.rollback()
        return jsonify({'error': '备件不存在'}), 404

    # INV-03 check for decrease: if new stock below safety, log warning
    if direction == 'decrease':
        spare = find_spare_part_by_id(spare_part_id, db)
        if spare and result['new_stock'] < spare['safety_stock']:
            create_warning(
                spare_part_id=spare_part_id,
                model_name=spare['model_name'],
                category=spare['category'],
                stock_qty=result['new_stock'],
                safety_stock=spare['safety_stock'],
                db=db
            )

    # Create adjustment record (no photo)
    adjustment = create_adjustment(
        employee_id=session['employee_id'],
        spare_part_id=spare_part_id,
        quantity=delta,
        class_name=class_name,
        shift_name=shift_name,
        db=db
    )

    db.commit()
    return jsonify({
        'new_stock': result['new_stock'],
        'adjustment_id': adjustment['id']
    })


# --- INV-05: Warning List ---

@inventory_bp.route('/warnings', methods=['GET'])
@login_required
def get_warnings():
    """Return paginated low-stock warning records.

    Query params:
        start_date: 'YYYY-MM-DD' (optional)
        end_date: 'YYYY-MM-DD' (optional)
        page: int (default 1)
        per_page: int (default 20, max 100)

    Returns:
        200: {'warnings': [...], 'total': int, 'page': int, 'total_pages': int}
        401: if not logged in (handled by @login_required)
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    try:
        page = int(request.args.get('page', 1))
    except ValueError:
        page = 1
    try:
        per_page = int(request.args.get('per_page', 20))
    except ValueError:
        per_page = 20

    if page < 1:
        page = 1
    if per_page < 1:
        per_page = 20

    result = list_warnings(get_db(), start_date=start_date, end_date=end_date, page=page, per_page=per_page)
    return jsonify(result)

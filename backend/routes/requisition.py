"""Requisition API routes.

Provides the POST endpoint for creating spare part requisitions
and the GET endpoint for listing requisitions with filtering/pagination.
Handles validation, delegates to process_requisition service.
"""
from flask import Blueprint, request, session, jsonify

from models.init_db import get_db
from models.requisition import list_requisitions, count_requisitions
from routes.auth import login_required
from services.requisition import process_requisition

requisition_bp = Blueprint('requisition', __name__, url_prefix='/api/requisitions')


@requisition_bp.route('/', methods=['GET'])
@login_required
def list_requisitions_endpoint():
    """Return paginated requisition records with filtering.

    Query params:
        page: Page number (default 1).
        per_page: Records per page (default 20, max 100).
        start_date: Filter records on or after this date (YYYY-MM-DD).
        end_date: Filter records on or before this date (YYYY-MM-DD).
        employee_id: Filter by 5-digit employee code.
        category: Filter by spare part category name.

    Returns:
        200: {records, total, page, per_page, total_pages}
        401: if not logged in (handled by @login_required)
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    per_page = min(per_page, 100)

    filters = {
        'start_date': request.args.get('start_date', '').strip(),
        'end_date': request.args.get('end_date', '').strip(),
        'employee_id': request.args.get('employee_id', '').strip(),
        'category': request.args.get('category', '').strip(),
    }
    filters = {k: v for k, v in filters.items() if v}

    db = get_db()
    records = list_requisitions(filters, page, per_page, db)
    total = count_requisitions(filters, db)
    total_pages = max(1, (total + per_page - 1) // per_page)

    return jsonify({
        'records': records,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': total_pages,
    })


@requisition_bp.route('/', methods=['POST'])
@login_required
def create_requisition_endpoint():
    """Create a new requisition with photo capture and stock deduction.

    Request body:
        {
            "items": [
                {"spare_part_id": 1, "quantity": 2},
                ...
            ]
        }

    Returns:
        201: {'records': [...], 'photo_path': '...'}
        400: {'error': '...'} on validation failure or insufficient stock
        401: if not logged in (handled by @login_required)
    """
    data = request.get_json(silent=True)
    if not data or 'items' not in data:
        return jsonify({'error': '请提供领用物品列表'}), 400

    items = data['items']

    # Validate items
    if not items or not isinstance(items, list):
        return jsonify({'error': '领用物品列表不能为空'}), 400

    for item in items:
        if not isinstance(item.get('spare_part_id'), int):
            return jsonify({'error': '备件ID必须为整数'}), 400
        if not isinstance(item.get('quantity'), int) or item['quantity'] < 1:
            return jsonify({'error': '领用数量必须为大于0的整数'}), 400

    try:
        result = process_requisition(
            employee_id=session['employee_id'],
            items=items,
            db=get_db()
        )
        return jsonify(result), 201
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

"""Shift calendar API routes.

Provides endpoints for viewing and managing the shift calendar.
GET is available to all authenticated users.
POST (modify) requires admin role.
"""
from flask import Blueprint, request, jsonify

from models.init_db import get_db
from models.shift_calendar import get_month_shifts, set_shifts
from routes.auth import login_required, admin_required
from services.shift_schedule import SHIFTS, CLASSES

shift_calendar_bp = Blueprint('shift_calendar', __name__,
                              url_prefix='/api/shift-calendar')

VALID_SHIFT_NAMES = [s[0] for s in SHIFTS]
VALID_CLASS_NAMES = CLASSES + ['休息']


@shift_calendar_bp.route('/<int:year>/<int:month>', methods=['GET'])
@login_required
def get_calendar(year, month):
    """Get shift calendar for a given year and month.

    Returns: {"shifts": [...], "year": year, "month": month}
    """
    db = get_db()
    shifts = get_month_shifts(year, month, db)
    return jsonify({
        'shifts': shifts,
        'year': year,
        'month': month,
    })


@shift_calendar_bp.route('', methods=['POST'])
@admin_required
def save_calendar():
    """Batch save shift calendar entries.

    Request body: {"shifts": [{year, month, day, shift_name, class_name}, ...]}
    Returns: {"success": true, "count": N}
    """
    data = request.get_json(silent=True)
    if not data or 'shifts' not in data:
        return jsonify({'error': '请提供班次数据'}), 400

    shifts = data['shifts']
    if not isinstance(shifts, list) or len(shifts) == 0:
        return jsonify({'error': '班次数据不能为空'}), 400

    # Validate each record
    for rec in shifts:
        if rec.get('shift_name') not in VALID_SHIFT_NAMES:
            return jsonify({
                'error': f'无效班次名称: {rec.get("shift_name")}'
            }), 400
        if rec.get('class_name') not in VALID_CLASS_NAMES:
            return jsonify({
                'error': f'无效班别名称: {rec.get("class_name")}'
            }), 400
        for field in ('year', 'month', 'day'):
            if not isinstance(rec.get(field), int):
                return jsonify({
                    'error': f'缺少或无效字段: {field}'
                }), 400

    db = get_db()
    set_shifts(shifts, db)

    return jsonify({
        'success': True,
        'count': len(shifts),
    })

"""YOLO class mapping API routes.

Provides CRUD endpoints for yolo_class_mappings table.
Used by the frontend YoloConfigView for managing YOLO ID -> category name mappings.
"""
from flask import Blueprint, request, jsonify

from models.yolo_class_mapping import find_all, find_by_class_id, upsert_mapping, delete_mapping
from models.init_db import get_db
from routes.auth import login_required

yolo_mapping_bp = Blueprint('yolo_mapping', __name__, url_prefix='/api/yolo-mappings')


@yolo_mapping_bp.route('/', methods=['GET'])
@login_required
def list_mappings():
    """Return all YOLO class mappings.

    Returns:
        200: {'mappings': [{'id': int, 'yolo_class_id': int, 'category_name': str}, ...]}
        401: if not logged in
    """
    mappings = find_all(get_db())
    return jsonify({'mappings': mappings})


@yolo_mapping_bp.route('/', methods=['POST'])
@login_required
def create_or_update_mapping():
    """Create or update a YOLO class mapping (upsert by yolo_class_id).

    Request body:
        {
            "yolo_class_id": 0,
            "category_name": "切刀类"
        }

    Returns:
        200: {'success': True, 'mapping': {...}}
        400: {'error': '...'} if validation fails
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': '请求格式错误'}), 400

    yolo_class_id = data.get('yolo_class_id')
    category_name = (data.get('category_name') or '').strip()

    if not isinstance(yolo_class_id, int):
        return jsonify({'error': 'yolo_class_id必须为整数'}), 400
    if not category_name:
        return jsonify({'error': 'category_name不能为空'}), 400

    upsert_mapping(yolo_class_id, category_name, get_db())
    get_db().commit()

    mapping = find_by_class_id(yolo_class_id, get_db())
    return jsonify({'success': True, 'mapping': mapping})


@yolo_mapping_bp.route('/categories', methods=['GET'])
@login_required
def list_mapping_categories():
    """Return distinct category names from YOLO class mappings.

    Returns:
        200: {'categories': ['切刀类', '吸嘴类', ...]}
    """
    db = get_db()
    rows = db.execute(
        'SELECT DISTINCT category_name FROM yolo_class_mappings ORDER BY category_name'
    ).fetchall()
    return jsonify({'categories': [r['category_name'] for r in rows]})


@yolo_mapping_bp.route('/<int:yolo_class_id>', methods=['DELETE'])
@login_required
def delete_mapping_endpoint(yolo_class_id):
    """Delete a YOLO class mapping by yolo_class_id.

    Returns:
        200: {'success': True}
        404: {'error': '映射不存在'} if not found
    """
    rowcount = delete_mapping(yolo_class_id, get_db())
    if rowcount == 0:
        return jsonify({'error': '映射不存在'}), 404
    get_db().commit()
    return jsonify({'success': True})

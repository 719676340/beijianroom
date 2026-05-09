"""Model upload and detector switching API routes.

Provides endpoints for:
- Uploading YOLO .pt model files
- Getting detector status (mock/yolo)
- Enabling/disabling YOLO detector

Decisions referenced:
- D-01: Single model replacement (instance/models/best.pt)
- D-02: Manual enable (not auto-switch)
- D-08: Admin-only routes via @admin_required
- D-09: 200MB file size limit
"""
import json
import os
import tempfile

from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename

from models.init_db import get_db
from models.yolo_class_mapping import find_all, upsert_mapping, delete_all
from routes.auth import admin_required
from services.detector import get_detector_service, switch_to_yolo, switch_to_mock, YoloDetector

model_upload_bp = Blueprint('model_upload', __name__, url_prefix='/api/models')


def _get_model_path():
    """Return the path to the current model file (instance/models/best.pt)."""
    return os.path.join(
        os.path.dirname(current_app.config['DATABASE_PATH']),
        'models', 'best.pt'
    )


def _get_model_dir():
    """Return the models directory path, creating it if needed."""
    model_dir = os.path.join(
        os.path.dirname(current_app.config['DATABASE_PATH']),
        'models'
    )
    os.makedirs(model_dir, exist_ok=True)
    return model_dir


def _get_meta_path():
    """Return path to model metadata JSON file."""
    return os.path.join(_get_model_dir(), 'model_meta.json')


def _save_meta(original_name, classes):
    """Save model metadata (original filename, class count)."""
    meta = {
        'original_name': original_name,
        'class_count': len(classes),
    }
    with open(_get_meta_path(), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False)


def _load_meta():
    """Load model metadata, returns None if not found."""
    try:
        with open(_get_meta_path(), 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


@model_upload_bp.route('/upload', methods=['POST'])
@admin_required
def upload_model():
    """Upload and replace YOLO .pt model file.

    Saves to instance/models/best.pt (D-01: single model replacement).
    Extracts class list from model.names after successful save.

    Request: multipart/form-data with 'file' field containing .pt file.

    Returns:
        200: {'message': '...', 'classes': {'0': 'class_a', '1': 'class_b'}}
        400: {'error': '...'} if file missing or not .pt
        413: {'error': '文件超过200MB限制'} if file too large
    """
    if 'file' not in request.files:
        return jsonify({'error': '未选择文件'}), 400

    file = request.files['file']
    if not file.filename or not file.filename.lower().endswith('.pt'):
        return jsonify({'error': '仅支持 .pt 模型文件'}), 400

    model_dir = _get_model_dir()
    target_path = os.path.join(model_dir, 'best.pt')

    # Write to temp file first, then atomic rename (prevents corruption on interruption)
    fd, tmp_path = tempfile.mkstemp(suffix='.pt', dir=model_dir)
    try:
        file.save(tmp_path)
        os.close(fd)

        # Verify the model can be loaded before committing
        from ultralytics import YOLO
        model = YOLO(tmp_path)
        classes = model.names  # {0: 'class_a', 1: 'class_b', ...}

        # Atomic replace
        os.replace(tmp_path, target_path)

        # Clear old mappings (user will re-configure categories for new model)
        # Keep spare_parts — they survive if category matches after re-mapping
        db = get_db()
        delete_all(db)
        # Auto-populate with English names so detection works immediately
        for class_id, class_name in classes.items():
            upsert_mapping(int(class_id), str(class_name), db)
        db.commit()

        # Reload detector so it uses the new model + DB mappings immediately
        switch_to_yolo(target_path, db)

        # Save model metadata (original filename)
        _save_meta(secure_filename(file.filename), classes)

        return jsonify({
            'message': '模型上传成功',
            'classes': {str(k): v for k, v in classes.items()},
        })
    except Exception as e:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        return jsonify({'error': f'模型加载失败: {str(e)}'}), 400


@model_upload_bp.route('/status', methods=['GET'])
@admin_required
def detector_status():
    """Return current detector type and model info.

    Returns:
        200: {
            'detector_type': 'yolo' | 'mock',
            'has_model': bool,
            'model_path': str | null,
            'classes': [{'yolo_class_id': int, 'category_name': str}, ...]
        }
    """
    from services.detector import YoloDetector
    detector = get_detector_service()
    is_yolo = isinstance(detector, YoloDetector) if detector else False
    model_path = _get_model_path()
    has_model = os.path.exists(model_path)

    # Get current class mappings
    mappings = find_all(get_db())

    # Get original model name from metadata
    meta = _load_meta() if has_model else None
    original_name = meta.get('original_name') if meta else None

    return jsonify({
        'detector_type': 'yolo' if is_yolo else 'mock',
        'has_model': has_model,
        'model_path': model_path if has_model else None,
        'model_name': original_name,
        'classes': mappings,
    })


@model_upload_bp.route('/enable', methods=['POST'])
@admin_required
def enable_yolo():
    """Switch from MockDetector to YoloDetector.

    Loads model from instance/models/best.pt.
    Updates config.json detection.mode to 'yolo' for restart persistence.

    Returns:
        200: {'success': True, 'message': 'YOLO检测已启用'}
        400: {'error': '未找到模型文件...'} if no model uploaded
    """
    model_path = _get_model_path()
    if not os.path.exists(model_path):
        return jsonify({'error': '未找到模型文件，请先上传'}), 400

    try:
        switch_to_yolo(model_path, get_db())
        return jsonify({'success': True, 'message': 'YOLO检测已启用'})
    except Exception as e:
        return jsonify({'error': f'启用失败: {str(e)}'}), 500


@model_upload_bp.route('/disable', methods=['POST'])
@admin_required
def disable_yolo():
    """Switch back to MockDetector.

    Updates config.json detection.mode to 'mock' for restart persistence.

    Returns:
        200: {'success': True, 'message': '已切换回模拟检测'}
    """
    switch_to_mock(get_db())
    return jsonify({'success': True, 'message': '已切换回模拟检测'})


@model_upload_bp.route('/mappings/batch', methods=['POST'])
@admin_required
def batch_save_mappings():
    """Batch upsert YOLO class ID -> category name mappings.

    Request body:
        {'mappings': [{'yolo_class_id': 0, 'category_name': '切刀类'}, ...]}

    Returns:
        200: {'success': True, 'saved_count': N}
        400: {'error': '...'} if validation fails
    """
    data = request.get_json(silent=True)
    if not data or 'mappings' not in data:
        return jsonify({'error': '请求格式错误'}), 400

    mappings = data['mappings']
    if not isinstance(mappings, list):
        return jsonify({'error': 'mappings must be an array'}), 400

    db = get_db()
    saved_count = 0
    new_categories = set()
    for m in mappings:
        if not isinstance(m.get('yolo_class_id'), int):
            continue
        category_name = (m.get('category_name') or '').strip()
        if category_name:
            upsert_mapping(m['yolo_class_id'], category_name, db)
            saved_count += 1
            new_categories.add(category_name)

    # Remove spare parts whose category is no longer mapped
    if new_categories:
        placeholders = ','.join(['?' for _ in new_categories])
        db.execute(
            f'DELETE FROM spare_parts WHERE category NOT IN ({placeholders})',
            list(new_categories)
        )
        db.execute(
            'DELETE FROM low_stock_warnings WHERE spare_part_id NOT IN (SELECT id FROM spare_parts)'
        )
    else:
        db.execute('DELETE FROM spare_parts')
        db.execute('DELETE FROM low_stock_warnings')

    db.commit()

    # Refresh YoloDetector's in-memory classes so changes take effect immediately
    detector = get_detector_service()
    if isinstance(detector, YoloDetector):
        detector.reload_classes(db)

    return jsonify({'success': True, 'saved_count': saved_count})

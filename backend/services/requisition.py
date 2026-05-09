"""Requisition service: photo capture, watermark, and processing orchestrator.

Provides the core business transaction for spare part requisitions:
- add_watermark(): Renders Chinese text watermark on camera frames
- capture_watermarked_photo(): Captures and saves a watermarked photo
- process_requisition(): Orchestrates the full requisition transaction
"""
import os
from datetime import datetime

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from flask import current_app

from models.employee import find_by_id as find_employee_by_id
from models.spare_part import find_by_id as find_spare_part_by_id, deduct_stock
from models.requisition import create_requisition
from models.inventory import create_warning
from services.camera import get_camera_service
from services.shift_schedule import get_shift_info

# Font candidates for Chinese text rendering (platform-specific)
_FONT_CANDIDATES = [
    '/System/Library/Fonts/STHeiti Light.ttc',           # macOS
    '/System/Library/Fonts/Hiragino Sans GB.ttc',        # macOS
    '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',    # Linux Ubuntu/Debian
    '/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc',  # Linux CentOS
    'C:/Windows/Fonts/msyh.ttc',                          # Windows Microsoft YaHei
]

_cached_font = None


def _get_font(size=28):
    """Get a font capable of rendering Chinese text.

    Tries platform-specific font candidates, falls back to default.
    Caches the loaded font for performance.
    """
    global _cached_font
    if _cached_font is not None:
        return _cached_font

    for font_path in _FONT_CANDIDATES:
        if os.path.exists(font_path):
            try:
                _cached_font = ImageFont.truetype(font_path, size)
                return _cached_font
            except (OSError, IOError):
                continue

    _cached_font = ImageFont.load_default()
    return _cached_font


def add_watermark(frame, text_lines, position='bottom-left'):
    """Add Chinese text watermark to an OpenCV frame.

    Args:
        frame: numpy BGR array (OpenCV format).
        text_lines: list of strings to render as watermark.
        position: watermark placement ('bottom-left' or 'top-left').

    Returns:
        Watermarked frame as numpy BGR array.
    """
    # Convert BGR (OpenCV) to RGB (Pillow)
    img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)
    font = _get_font(28)

    # Calculate text positions
    line_height = 36
    padding = 10

    if position == 'bottom-left':
        y_start = img.height - len(text_lines) * line_height - padding
    else:
        y_start = padding

    for i, line in enumerate(text_lines):
        y = y_start + i * line_height
        # Yellow text color (255, 255, 0) in RGB
        draw.text((padding, y), line, fill=(255, 255, 0), font=font)

    # Convert RGB (Pillow) back to BGR (OpenCV)
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def capture_watermarked_photo(frame, employee_id, items, db):
    """Capture a watermarked photo for requisition evidence.

    Args:
        frame: numpy BGR array from camera.
        employee_id: integer PK of the employee.
        items: list of dicts with spare_part_id and quantity.
        db: sqlite3 connection.

    Returns:
        Filename string (relative path within photos directory).
    """
    # Look up employee info
    employee = find_employee_by_id(employee_id, db)
    employee_name = employee['name'] if employee else '未知'
    employee_id_str = employee['employee_id'] if employee else '00000'

    # Get shift info
    class_name, shift_name = get_shift_info()

    # Build watermark text lines
    now = datetime.now()
    timestamp_str = now.strftime('%Y-%m-%d %H:%M:%S')
    line1 = f'工号: {employee_id_str} {employee_name}'
    line2 = f'{timestamp_str} {class_name}{shift_name}'

    # Add watermark
    watermarked = add_watermark(frame, [line1, line2])

    # Generate filename and save
    filename = f'{now.strftime("%Y%m%d_%H%M%S")}_{employee_id_str}.jpg'
    instance_dir = os.path.dirname(current_app.config['DATABASE_PATH'])
    photo_dir = os.path.join(instance_dir, 'photos')
    os.makedirs(photo_dir, exist_ok=True)
    filepath = os.path.join(photo_dir, filename)

    # Save as JPEG with quality 90
    img = Image.fromarray(cv2.cvtColor(watermarked, cv2.COLOR_BGR2RGB))
    img.save(filepath, 'JPEG', quality=90)

    return filename


def process_requisition(employee_id, items, db):
    """Orchestrate the full requisition transaction.

    Steps:
    1. Get camera frame (raises ValueError if disconnected)
    2. Validate all items (check existence and stock)
    3. Capture watermarked photo
    4. Deduct stock for each item
    5. Create requisition records
    6. Commit transaction

    Args:
        employee_id: integer PK of the employee.
        items: list of dicts with 'spare_part_id' and 'quantity'.
        db: sqlite3 connection.

    Returns:
        dict with 'records' (list) and 'photo_path' (string).

    Raises:
        ValueError: if camera disconnected or insufficient stock.
    """
    # Step 1: Get camera frame
    camera = get_camera_service()
    frame = camera.get_frame()
    if frame is None:
        raise ValueError('摄像头未连接，无法拍照')

    # Step 2: Validate all items first
    for item in items:
        spare_part = find_spare_part_by_id(item['spare_part_id'], db)
        if spare_part is None:
            raise ValueError(f'备件不存在: ID={item["spare_part_id"]}')
        if spare_part['stock_qty'] < item['quantity']:
            raise ValueError(
                f'库存不足: {spare_part["model_name"]} 当前库存 {spare_part["stock_qty"]}，'
                f'需要 {item["quantity"]}'
            )

    # Step 3: Capture watermarked photo
    photo_filename = capture_watermarked_photo(frame, employee_id, items, db)

    # Step 4 & 5: Deduct stock and create records
    class_name, shift_name = get_shift_info()
    records = []

    for item in items:
        rowcount = deduct_stock(item['spare_part_id'], item['quantity'], db)
        if rowcount == 0:
            raise ValueError(
                f'库存扣减失败: 备件ID={item["spare_part_id"]}'
            )

        # INV-03: Check post-deduction stock against safety level
        spare = find_spare_part_by_id(item['spare_part_id'], db)
        if spare['stock_qty'] < spare['safety_stock']:
            create_warning(
                spare_part_id=spare['id'],
                model_name=spare['model_name'],
                category=spare['category'],
                stock_qty=spare['stock_qty'],
                safety_stock=spare['safety_stock'],
                db=db
            )

        record = create_requisition(
            employee_id=employee_id,
            spare_part_id=item['spare_part_id'],
            quantity=item['quantity'],
            photo_path=photo_filename,
            class_name=class_name,
            shift_name=shift_name,
            db=db
        )
        records.append(record)

    # Step 6: Commit
    db.commit()

    return {
        'records': records,
        'photo_path': photo_filename,
    }

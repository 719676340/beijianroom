"""Tests for requisition service: watermark, photo capture, process_requisition."""

import os
from unittest.mock import patch, MagicMock

import numpy as np
import pytest

from services.requisition import add_watermark, capture_watermarked_photo, process_requisition
from models.inventory import list_warnings


def test_add_watermark_modifies_frame(app):
    """add_watermark changes pixel values but preserves frame shape."""
    with app.app_context():
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        text_lines = ['test line 1', 'test line 2']
        result = add_watermark(frame, text_lines)

        assert result.shape == frame.shape
        # Pixel values should differ because watermark text was drawn
        assert not np.array_equal(result, frame)


def test_add_watermark_chinese_text(app):
    """add_watermark handles Chinese text without crashing."""
    with app.app_context():
        frame = np.zeros((200, 300, 3), dtype=np.uint8)
        text_lines = ['工号: 10001 张三', '2026-03-30 08:30:15 甲班早班']
        result = add_watermark(frame, text_lines)

        assert result is not None
        assert result.shape == frame.shape


def test_capture_watermarked_photo_saves_file(app):
    """capture_watermarked_photo saves a JPEG file and returns filename."""
    with app.app_context():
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

        # Create a fake frame to pass directly
        fake_frame = np.zeros((480, 640, 3), dtype=np.uint8)

        filename = capture_watermarked_photo(
            frame=fake_frame,
            employee_id=1,
            items=[{'spare_part_id': 1, 'quantity': 1}],
            db=db
        )

        assert filename.endswith('.jpg')
        # Verify the file exists
        instance_dir = os.path.dirname(app.config['DATABASE_PATH'])
        photo_path = os.path.join(instance_dir, 'photos', filename)
        assert os.path.exists(photo_path)


def test_process_requisition_camera_disconnected(app):
    """process_requisition raises ValueError when camera returns None."""
    with app.app_context():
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

        mock_service = MagicMock()
        mock_service.get_frame.return_value = None

        with patch('services.requisition.get_camera_service', return_value=mock_service):
            with pytest.raises(ValueError, match='摄像头未连接'):
                process_requisition(
                    employee_id=1,
                    items=[{'spare_part_id': 1, 'quantity': 1}],
                    db=db
                )


def test_low_stock_warning_logged(app):
    """INV-03: low-stock warning inserted when stock drops below safety threshold."""
    with app.app_context():
        from models.init_db import get_db
        db = get_db()

        # Insert employee and spare part with stock_qty=3, safety_stock=5
        db.execute(
            'INSERT INTO employees (employee_id, name) VALUES (?, ?)',
            ('10001', '张三')
        )
        db.execute(
            'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) '
            'VALUES (?, ?, ?, ?, ?)',
            ('切刀类', '上切刀', 'ZL25-01', 3, 5)
        )
        db.commit()

        mock_service = MagicMock()
        mock_service.get_frame.return_value = np.zeros((480, 640, 3), dtype=np.uint8)

        with patch('services.requisition.get_camera_service', return_value=mock_service):
            with patch('services.requisition.get_shift_info', return_value=('甲班', '早班')):
                result = process_requisition(
                    employee_id=1,
                    items=[{'spare_part_id': 1, 'quantity': 2}],
                    db=db
                )

        # Verify requisition succeeded
        assert 'records' in result
        assert len(result['records']) == 1

        # Verify low-stock warning was inserted
        warnings = list_warnings(db)
        assert len(warnings) == 1
        assert warnings[0]['spare_part_id'] == 1
        assert warnings[0]['model_name'] == '上切刀'
        assert warnings[0]['category'] == '切刀类'
        assert warnings[0]['stock_qty'] == 1  # 3 - 2 = 1
        assert warnings[0]['safety_stock'] == 5

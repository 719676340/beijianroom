"""Unit tests for YoloDetector class and detector switch functions.

Tests cover:
- YoloDetector instantiation with mocked YOLO model
- YoloDetector.detect() returns valid DetectionResult list
- YoloDetector.get_classes() returns classes dict
- switch_to_yolo() replaces global detector
- switch_to_mock() replaces global detector
- _update_config_detection_mode() writes config.json
"""
import json
import os
import sys
import tempfile

import pytest
from unittest.mock import MagicMock, patch


def _make_mock_ultralytics():
    """Create a mock ultralytics module with YOLO class."""
    mock_yolo_class = MagicMock()
    mock_model = MagicMock()
    mock_model.names = {0: 'cutter', 1: 'nozzle', 2: 'bearing'}
    mock_yolo_class.return_value = mock_model
    mock_ultralytics = MagicMock()
    mock_ultralytics.YOLO = mock_yolo_class
    mock_ultralytics.YOLO.return_value = mock_model
    return mock_ultralytics, mock_yolo_class, mock_model


class TestYoloDetectorClass:
    """Tests for YoloDetector implementation."""

    def test_instantiation_with_mock(self):
        """YoloDetector can be instantiated with a mock YOLO model."""
        mock_ultralytics, mock_yolo_class, mock_model = _make_mock_ultralytics()
        mock_model.names = {0: 'cutter', 1: 'nozzle'}

        from services.detector import YoloDetector

        # Patch the import inside YoloDetector.__init__ by patching ultralytics module
        with patch.dict(sys.modules, {'ultralytics': mock_ultralytics}):
            detector = YoloDetector(
                model_path='/fake/path/best.pt',
                classes={0: '切刀类', 1: '吸嘴类'},
                conf_threshold=0.5
            )
            assert detector._classes == {0: '切刀类', 1: '吸嘴类'}
            assert detector._conf_threshold == 0.5
            mock_yolo_class.assert_called_once_with('/fake/path/best.pt')

    def test_get_classes_returns_dict(self):
        """YoloDetector.get_classes() returns a copy of the classes dict."""
        mock_ultralytics, mock_yolo_class, mock_model = _make_mock_ultralytics()
        mock_model.names = {0: 'cutter', 1: 'nozzle'}

        from services.detector import YoloDetector

        with patch.dict(sys.modules, {'ultralytics': mock_ultralytics}):
            detector = YoloDetector(
                model_path='/fake/path/best.pt',
                classes={0: '切刀类', 1: '吸嘴类'},
            )
            classes = detector.get_classes()
            assert classes == {0: '切刀类', 1: '吸嘴类'}
            assert classes is not detector._classes  # Should be a copy

    def test_detect_returns_empty_for_none_frame(self):
        """detect(None) returns empty list (no frame provided)."""
        mock_ultralytics, mock_yolo_class, mock_model = _make_mock_ultralytics()
        mock_model.names = {0: 'cutter'}

        from services.detector import YoloDetector

        with patch.dict(sys.modules, {'ultralytics': mock_ultralytics}):
            detector = YoloDetector(
                model_path='/fake/path/best.pt',
                classes={0: '切刀类'},
            )
            results = detector.detect(None)
            assert results == []

    def test_detect_calls_model_predict(self):
        """detect() calls YOLO model.predict() with the given frame."""
        mock_ultralytics, mock_yolo_class, mock_model = _make_mock_ultralytics()
        mock_model.names = {0: 'cutter'}

        from services.detector import YoloDetector

        # Mock a results object
        import numpy as np
        mock_box = MagicMock()
        mock_box.cls = [0.0]
        mock_box.conf = [0.95]
        mock_box.xyxy = [np.array([100, 100, 200, 200])]

        mock_result = MagicMock()
        mock_result.boxes = [mock_box]
        mock_model.predict.return_value = [mock_result]

        with patch.dict(sys.modules, {'ultralytics': mock_ultralytics}):
            detector = YoloDetector(
                model_path='/fake/path/best.pt',
                classes={0: '切刀类'},
                conf_threshold=0.5
            )

            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            results = detector.detect(frame)

            mock_model.predict.assert_called_once()
            assert len(results) == 1
            assert results[0].class_id == 0
            assert results[0].class_name == '切刀类'
            assert results[0].confidence == 0.95
            assert results[0].bbox == [100, 100, 200, 200]

    def test_detect_unknown_class_id(self):
        """detect() handles class IDs not in the classes dict."""
        import numpy as np
        mock_ultralytics, mock_yolo_class, mock_model = _make_mock_ultralytics()
        mock_model.names = {0: 'cutter'}

        from services.detector import YoloDetector

        mock_box = MagicMock()
        mock_box.cls = [99.0]  # Unknown class ID
        mock_box.conf = [0.9]
        mock_box.xyxy = [np.array([10, 10, 100, 100])]

        mock_result = MagicMock()
        mock_result.boxes = [mock_box]
        mock_model.predict.return_value = [mock_result]

        with patch.dict(sys.modules, {'ultralytics': mock_ultralytics}):
            detector = YoloDetector(
                model_path='/fake/path/best.pt',
                classes={0: '切刀类'},
            )

            import numpy as np
            results = detector.detect(np.zeros((100, 100, 3), dtype=np.uint8))

            assert len(results) == 1
            assert results[0].class_id == 99
            assert results[0].class_name == '未知(99)'  # Falls back to unknown label


class TestSwitchFunctions:
    """Tests for switch_to_yolo() and switch_to_mock()."""

    def test_switch_to_yolo_replaces_singleton(self):
        """switch_to_yolo() creates a YoloDetector and updates global _detector_service."""
        mock_ultralytics, mock_yolo_class, mock_model = _make_mock_ultralytics()
        mock_model.names = {0: 'cutter'}

        from services.detector import switch_to_yolo, get_detector_service, YoloDetector
        from unittest.mock import MagicMock

        # Create a mock db
        mock_db = MagicMock()
        mock_db.execute.return_value.fetchall.return_value = [
            {'id': 1, 'yolo_class_id': 0, 'category_name': '切刀类'}
        ]

        # Patch _update_config_detection_mode to avoid file I/O
        # Patch ultralytics module to avoid import error
        with patch.dict(sys.modules, {'ultralytics': mock_ultralytics}):
            with patch('services.detector._update_config_detection_mode'):
                detector = switch_to_yolo('/fake/model.pt', mock_db)

            assert isinstance(detector, YoloDetector)
            current = get_detector_service()
            assert isinstance(current, YoloDetector)

    def test_switch_to_mock_replaces_singleton(self):
        """switch_to_mock() creates a MockDetector and updates global _detector_service."""
        from services.detector import switch_to_mock, get_detector_service, MockDetector
        from unittest.mock import MagicMock

        mock_db = MagicMock()
        mock_db.execute.return_value.fetchall.return_value = []

        with patch('services.detector._update_config_detection_mode'):
            detector = switch_to_mock(mock_db)

        assert isinstance(detector, MockDetector)
        current = get_detector_service()
        assert isinstance(current, MockDetector)

    def test_switch_to_yolo_loads_classes_from_db(self):
        """switch_to_yolo() uses class mappings from DB for class names."""
        mock_ultralytics, mock_yolo_class, mock_model = _make_mock_ultralytics()
        mock_model.names = {0: 'cutter', 1: 'nozzle', 2: 'bearing'}

        from services.detector import switch_to_yolo
        from unittest.mock import MagicMock

        mock_db = MagicMock()
        # DB has mappings for class 0 and 2, but not 1
        mock_db.execute.return_value.fetchall.return_value = [
            {'id': 1, 'yolo_class_id': 0, 'category_name': '切刀类'},
            {'id': 2, 'yolo_class_id': 2, 'category_name': '轴承类'},
        ]

        with patch.dict(sys.modules, {'ultralytics': mock_ultralytics}):
            with patch('services.detector._update_config_detection_mode'):
                detector = switch_to_yolo('/fake/model.pt', mock_db)

            # Detector should use DB mappings (not model names)
            classes = detector.get_classes()
            assert classes[0] == '切刀类'
            assert classes[2] == '轴承类'


class TestUpdateConfigDetectionMode:
    """Tests for _update_config_detection_mode()."""

    def test_writes_mode_to_config_json(self):
        """_update_config_detection_mode() writes 'yolo' or 'mock' to config.json."""
        from services.detector import _update_config_detection_mode

        # The function writes to <module_dir>/config.json
        # We need to test it by checking the file is created
        # Use a temp directory to avoid polluting the real config

        # Save original __file__ and replace it with a temp module path
        import services.detector
        original_file = services.detector.__file__
        temp_dir = tempfile.mkdtemp()
        temp_config_path = os.path.join(temp_dir, 'config.json')

        try:
            # Create a fake module file in temp dir so __file__ points there
            temp_module_file = os.path.join(temp_dir, 'detector_temp.py')
            with open(temp_module_file, 'w') as f:
                f.write('# fake')

            # Patch __file__ so the function writes to our temp location
            services.detector.__file__ = temp_module_file

            _update_config_detection_mode('yolo')

            assert os.path.exists(temp_config_path), f"Config not written to {temp_config_path}"
            with open(temp_config_path) as f:
                data = json.load(f)
            assert data['detection']['mode'] == 'yolo'

            _update_config_detection_mode('mock')

            with open(temp_config_path) as f:
                data = json.load(f)
            assert data['detection']['mode'] == 'mock'
        finally:
            services.detector.__file__ = original_file

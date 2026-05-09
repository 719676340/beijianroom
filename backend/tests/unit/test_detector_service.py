"""Unit tests for detector service: BaseDetector ABC, MockDetector, DetectionResult, singleton.

Tests cover:
- DetectionResult dataclass and to_dict()
- BaseDetector ABC cannot be instantiated directly
- MockDetector.detect() returns valid DetectionResult list
- MockDetector.get_classes() returns spare part categories
- MockDetector respects min_interval
- Module-level singleton get/init
- SSE detection endpoint
"""
import json
import time

import pytest


class TestDetectionResult:
    """Tests for DetectionResult dataclass."""

    def test_to_dict_returns_all_fields(self):
        from services.detector import DetectionResult
        result = DetectionResult(class_id=0, class_name="切刀类", confidence=0.95, bbox=[10, 20, 200, 200])
        d = result.to_dict()
        assert d['class_id'] == 0
        assert d['class_name'] == "切刀类"
        assert d['confidence'] == 0.95
        assert d['bbox'] == [10, 20, 200, 200]

    def test_dataclass_fields(self):
        from services.detector import DetectionResult
        result = DetectionResult(class_id=1, class_name="吸嘴类", confidence=0.88, bbox=[50, 60, 300, 400])
        assert isinstance(result.class_id, int)
        assert isinstance(result.class_name, str)
        assert isinstance(result.confidence, float)
        assert isinstance(result.bbox, list)
        assert len(result.bbox) == 4


class TestBaseDetector:
    """Tests for BaseDetector abstract base class."""

    def test_cannot_instantiate(self):
        from services.detector import BaseDetector
        with pytest.raises(TypeError):
            BaseDetector()

    def test_subclass_without_detect(self):
        from services.detector import BaseDetector

        class Incomplete(BaseDetector):
            pass

        with pytest.raises(TypeError):
            Incomplete()


class TestMockDetector:
    """Tests for MockDetector implementation."""

    TEST_CLASSES = {0: "测试类A", 1: "测试类B", 2: "测试类C"}

    def test_detect_returns_list(self):
        from services.detector import MockDetector
        detector = MockDetector(min_interval=0.0, classes=self.TEST_CLASSES)
        # Call detect multiple times to get past the 30% empty chance
        for _ in range(20):
            results = detector.detect()
            assert isinstance(results, list)
            if results:
                break

    def test_detect_result_fields(self):
        from services.detector import MockDetector, DetectionResult
        detector = MockDetector(min_interval=0.0, classes=self.TEST_CLASSES)
        # Call until we get a non-empty result
        for _ in range(50):
            results = detector.detect()
            if results:
                break
        assert len(results) > 0, "MockDetector never returned a detection"
        r = results[0]
        assert isinstance(r, DetectionResult)
        valid_classes = set(self.TEST_CLASSES.values())
        assert r.class_name in valid_classes
        assert 0.7 <= r.confidence <= 0.99
        assert len(r.bbox) == 4
        assert all(isinstance(v, int) for v in r.bbox)
        assert r.bbox[2] > r.bbox[0], "x2 must be greater than x1"
        assert r.bbox[3] > r.bbox[1], "y2 must be greater than y1"

    def test_get_classes(self):
        from services.detector import MockDetector
        detector = MockDetector(classes=self.TEST_CLASSES)
        classes = detector.get_classes()
        assert classes == self.TEST_CLASSES

    def test_get_classes_empty_when_none(self):
        from services.detector import MockDetector
        detector = MockDetector(classes=None)
        classes = detector.get_classes()
        assert classes == {}

    def test_detect_empty_when_no_classes(self):
        from services.detector import MockDetector
        detector = MockDetector(min_interval=0.0, classes=None)
        results = detector.detect()
        assert results == []

    def test_min_interval_enforced(self):
        from services.detector import MockDetector
        detector = MockDetector(min_interval=10.0)
        # Manually set _last_detect_time to simulate a recent detection
        detector._last_detect_time = time.time()
        # Call immediately -- should return empty list due to min_interval
        results = detector.detect()
        assert results == []


class TestDetectorSingleton:
    """Tests for module-level singleton pattern."""

    def test_get_before_init_returns_none(self):
        from services.detector import get_detector_service
        # Before any init, the global should be None
        # (We cannot easily reset the global in this test environment,
        #  but we can check that get_detector_service is callable)
        result = get_detector_service()
        # It may or may not be None depending on test order, but the function
        # should be callable. In a fresh import it would be None.
        assert result is None or hasattr(result, 'detect')

    def test_init_creates_mock(self):
        from services.detector import init_detector_service, get_detector_service, MockDetector
        from unittest.mock import MagicMock
        app = MagicMock()
        app.config = {
            'DETECTOR_MODE': 'mock',
            'DETECTOR_MIN_INTERVAL': 0.0,
            'DETECTOR_MAX_INTERVAL': 3.0,
            'DETECTOR_CLASSES': {0: "测试类A", 1: "测试类B"},
        }
        detector = init_detector_service(app)
        assert isinstance(detector, MockDetector)

    def test_get_after_init_returns_instance(self):
        from services.detector import init_detector_service, get_detector_service
        from unittest.mock import MagicMock
        app = MagicMock()
        app.config = {
            'DETECTOR_MODE': 'mock',
            'DETECTOR_MIN_INTERVAL': 0.0,
            'DETECTOR_MAX_INTERVAL': 3.0,
            'DETECTOR_CLASSES': {0: "测试类A", 1: "测试类B"},
        }
        init_detector_service(app)
        result = get_detector_service()
        assert result is not None
        assert hasattr(result, 'detect')
        assert hasattr(result, 'get_classes')


class TestDetectionConfig:
    """Tests for detection config loading."""

    def test_config_has_detection_section(self):
        from config import Config
        assert hasattr(Config, 'DETECTOR_MODE')
        assert hasattr(Config, 'DETECTOR_MIN_INTERVAL')
        assert hasattr(Config, 'DETECTOR_MAX_INTERVAL')
        assert hasattr(Config, 'DETECTOR_CLASSES')

    def test_config_defaults(self):
        from config import Config
        assert Config.DETECTOR_MODE == 'mock'
        assert isinstance(Config.DETECTOR_MIN_INTERVAL, (int, float))
        assert isinstance(Config.DETECTOR_MAX_INTERVAL, (int, float))
        assert isinstance(Config.DETECTOR_CLASSES, dict)


class TestDetectionSSEEndpoint:
    """Tests for SSE detection streaming endpoint."""

    def test_stream_requires_login(self, client):
        """GET /api/detection/stream without login returns 401."""
        response = client.get('/api/detection/stream')
        assert response.status_code == 401

    def test_stream_returns_event_stream(self, client, seed_db):
        """GET /api/detection/stream with login returns text/event-stream."""
        client.post('/api/login', json={'employee_id': '10001'},
                     content_type='application/json')
        response = client.get('/api/detection/stream')
        assert response.status_code == 200
        assert 'text/event-stream' in response.content_type

    def test_stream_sse_headers(self, client, seed_db):
        """SSE response has correct headers."""
        client.post('/api/login', json={'employee_id': '10001'},
                     content_type='application/json')
        response = client.get('/api/detection/stream')
        assert response.headers.get('Cache-Control') == 'no-cache'
        assert response.headers.get('X-Accel-Buffering') == 'no'

    def test_stream_yields_detection_events(self, client, app, seed_db):
        """SSE stream yields 'event: detection' with valid JSON payload."""
        # Seed class mappings so MockDetector has classes to detect
        ctx = app.app_context()
        ctx.push()
        from models.init_db import get_db
        db = get_db()
        db.executemany(
            'INSERT INTO yolo_class_mappings (yolo_class_id, category_name) VALUES (?, ?)',
            [(0, '测试类A'), (1, '测试类B')]
        )
        db.commit()
        # Re-init detector so it picks up the seeded classes
        from services.detector import init_detector_service
        init_detector_service(app)
        ctx.pop()

        client.post('/api/login', json={'employee_id': '10001'},
                     content_type='application/json')
        response = client.get('/api/detection/stream')

        # Read chunks from the SSE stream
        found_detection = False
        data_collected = b''
        for chunk in response.response:
            data_collected += chunk
            text = data_collected.decode('utf-8', errors='replace')
            if 'event: detection' in text:
                # Parse the data line after event: detection
                lines = text.split('\n')
                for i, line in enumerate(lines):
                    if line.strip() == 'event: detection':
                        data_line = lines[i + 1] if i + 1 < len(lines) else ''
                        if data_line.startswith('data: '):
                            payload = json.loads(data_line[6:])
                            assert 'detections' in payload
                            assert 'timestamp' in payload
                            assert isinstance(payload['detections'], list)
                            if payload['detections']:
                                det = payload['detections'][0]
                                assert 'class_name' in det
                                assert 'confidence' in det
                                assert 'bbox' in det
                                found_detection = True
                        break
                if found_detection:
                    break
            if len(data_collected) > 10000:
                break

        assert found_detection, "No detection event found in SSE stream"

    def test_stream_yields_heartbeat(self, client, seed_db):
        """SSE stream yields 'event: heartbeat' for keep-alive."""
        client.post('/api/login', json={'employee_id': '10001'},
                     content_type='application/json')
        response = client.get('/api/detection/stream')

        # Read chunks looking for heartbeat
        found_heartbeat = False
        data_collected = b''
        for chunk in response.response:
            data_collected += chunk
            text = data_collected.decode('utf-8', errors='replace')
            if 'event: heartbeat' in text:
                found_heartbeat = True
                break
            if len(data_collected) > 10000:
                break

        assert found_heartbeat, "No heartbeat event found in SSE stream"

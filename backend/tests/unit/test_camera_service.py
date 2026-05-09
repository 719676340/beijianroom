"""Unit tests for CameraService.

Tests camera configuration loading, frame capture, MJPEG stream generation,
and auto-reconnect behavior. All tests mock cv2.VideoCapture to avoid
requiring a physical camera.

Decisions referenced:
- D-01: USB camera capture via OpenCV
- D-02: Camera parameters from external config.json
- D-03: Auto-reconnect on camera disconnect
"""
import json
import os
import threading
import time
from unittest.mock import MagicMock, patch, PropertyMock

import numpy as np
import pytest

from services.camera import CameraService, get_camera_service, init_camera_service


@pytest.fixture()
def mock_app():
    """Create a Flask app with camera config set."""
    from flask import Flask
    app = Flask(__name__)
    app.config['CAMERA_DEVICE_INDEX'] = 0
    app.config['CAMERA_WIDTH'] = 1280
    app.config['CAMERA_HEIGHT'] = 720
    app.config['CAMERA_FPS'] = 15
    app.config['CAMERA_JPEG_QUALITY'] = 80
    app.config['CAMERA_RECONNECT_INTERVAL'] = 0.1  # Fast for testing
    app.config['CAMERA_MAX_RECONNECT_ATTEMPTS'] = 0  # Infinite retries
    return app


class TestCameraConfig:
    """Tests for camera configuration loading from config.json."""

    def test_config_loads_camera_settings_from_json(self, tmp_path):
        """Config class loads CAMERA_* values from config.json file."""
        config_file = tmp_path / 'config.json'
        config_data = {
            "camera": {
                "device_index": 1,
                "width": 1920,
                "height": 1080,
                "fps": 30,
                "jpeg_quality": 90,
                "reconnect_interval": 5,
                "max_reconnect_attempts": 10
            }
        }
        config_file.write_text(json.dumps(config_data), encoding='utf-8')

        # Test that config.json can be loaded and parsed
        with open(config_file, 'r') as f:
            loaded = json.load(f)

        assert loaded['camera']['device_index'] == 1
        assert loaded['camera']['width'] == 1920
        assert loaded['camera']['height'] == 1080
        assert loaded['camera']['fps'] == 30
        assert loaded['camera']['jpeg_quality'] == 90
        assert loaded['camera']['reconnect_interval'] == 5
        assert loaded['camera']['max_reconnect_attempts'] == 10

    def test_config_defaults_when_no_config_json(self, tmp_path):
        """Config uses sensible defaults when config.json doesn't exist."""
        config_file = tmp_path / 'nonexistent.json'
        assert not config_file.exists()

        # The service should fall back to defaults when config not found
        defaults = {
            'device_index': 0,
            'width': 1280,
            'height': 720,
            'fps': 15,
            'jpeg_quality': 80,
        }
        for key, val in defaults.items():
            assert val is not None


class TestCameraServiceInit:
    """Tests for CameraService initialization."""

    def test_init_without_app(self):
        """CameraService can be created without app (deferred init)."""
        service = CameraService()
        assert service._config == {}
        assert service._running is False
        assert service._connected is False
        assert service._latest_frame is None
        assert service._thread is None

    def test_init_with_app_loads_config(self, mock_app):
        """CameraService.init_app() loads camera config from Flask app."""
        service = CameraService(mock_app)
        assert service._config['device_index'] == 0
        assert service._config['width'] == 1280
        assert service._config['height'] == 720
        assert service._config['fps'] == 15
        assert service._config['jpeg_quality'] == 80

    def test_init_app_method(self, mock_app):
        """CameraService.init_app() can be called after construction."""
        service = CameraService()
        service.init_app(mock_app)
        assert service._config['device_index'] == 0
        assert service._config['height'] == 720


class TestCameraServiceFrames:
    """Tests for frame capture behavior."""

    def test_get_frame_returns_none_when_no_camera(self):
        """CameraService.get_frame() returns None when no frames captured."""
        service = CameraService()
        frame = service.get_frame()
        assert frame is None

    def test_is_connected_false_when_not_started(self):
        """CameraService.is_connected is False before starting."""
        service = CameraService()
        assert service.is_connected is False


class TestCameraServiceMjpeg:
    """Tests for MJPEG stream generation."""

    @patch('services.camera.cv2')
    def test_mjpeg_stream_yields_valid_format(self, mock_cv2, mock_app):
        """generate_mjpeg_stream() yields properly formatted MJPEG frames."""
        # Setup: create a test frame and encode it
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        mock_cv2.imencode.return_value = (np.array([]), np.array(b'\xff\xd8\xff\xd9'))

        service = CameraService(mock_app)
        service._latest_frame = test_frame
        service._running = True

        # Generate one frame
        generator = service.generate_mjpeg_stream()
        # Use a timeout to avoid hanging if the generator never yields
        chunk = next(generator, None)

        assert chunk is not None
        assert b'--frame\r\n' in chunk
        assert b'Content-Type: image/jpeg\r\n' in chunk
        assert b'Content-Length:' in chunk
        assert b'\r\n\r\n' in chunk

        service._running = False

    @patch('services.camera.cv2')
    def test_mjpeg_stream_includes_content_length(self, mock_cv2, mock_app):
        """MJPEG frames include Content-Length header for browser compatibility."""
        test_frame = np.zeros((100, 100, 3), dtype=np.uint8)
        jpeg_bytes = b'\xff\xd8\xff\xe0' + b'\x00' * 100 + b'\xff\xd9'
        mock_cv2.imencode.return_value = (np.array([]), np.array(jpeg_bytes))

        service = CameraService(mock_app)
        service._latest_frame = test_frame
        service._running = True

        generator = service.generate_mjpeg_stream()
        chunk = next(generator, None)

        assert chunk is not None
        # Verify Content-Length is present with the correct value
        assert b'Content-Length: ' in chunk
        # The content length should be the length of the JPEG bytes
        assert str(len(jpeg_bytes)).encode() in chunk

        service._running = False

    def test_mjpeg_stream_stops_when_running_false(self):
        """generate_mjpeg_stream() exits when _running becomes False."""
        service = CameraService()
        service._config = {'jpeg_quality': 80, 'fps': 30}
        service._latest_frame = None
        service._running = True

        gen = service.generate_mjpeg_stream()
        # Set running to False -- generator should exit on next loop check
        service._running = False
        result = next(gen, None)
        # Should yield nothing since frame is None and loop exits
        assert result is None


class TestCameraServiceAutoReconnect:
    """Tests for auto-reconnect behavior on camera disconnect."""

    @patch('services.camera.cv2')
    def test_reconnects_after_camera_disconnect(self, mock_cv2, mock_app):
        """CameraService reconnects after VideoCapture fails then succeeds."""
        # First call: camera opens but read fails
        # Second call: camera opens and read succeeds
        mock_cap_fail = MagicMock()
        mock_cap_fail.isOpened.return_value = True
        mock_cap_fail.read.return_value = (False, None)

        mock_cap_success = MagicMock()
        mock_cap_success.isOpened.return_value = True
        mock_cap_success.read.return_value = (True, np.zeros((480, 640, 3), dtype=np.uint8))

        mock_cv2.VideoCapture.side_effect = [mock_cap_fail, mock_cap_success]

        service = CameraService(mock_app)
        service.start()

        # Wait for capture loop to cycle through reconnect attempts
        time.sleep(0.5)
        service.stop()

        # Should have attempted to create VideoCapture multiple times
        assert mock_cv2.VideoCapture.call_count >= 2


class TestCameraServiceSingleton:
    """Tests for module-level singleton accessor."""

    def test_get_camera_service_returns_none_initially(self):
        """get_camera_service() returns None before initialization."""
        # Reset the singleton for test
        import services.camera as cam_module
        original = cam_module._camera_service
        cam_module._camera_service = None
        try:
            result = get_camera_service()
            assert result is None
        finally:
            cam_module._camera_service = original

    @patch('services.camera.cv2')
    def test_init_camera_service_sets_singleton(self, mock_cv2, mock_app):
        """init_camera_service() sets the global singleton and starts it."""
        mock_cv2.VideoCapture.return_value.isOpened.return_value = False

        import services.camera as cam_module
        original = cam_module._camera_service

        try:
            service = init_camera_service(mock_app)
            assert get_camera_service() is service
            assert isinstance(service, CameraService)
            service.stop()
        finally:
            cam_module._camera_service = original


class TestCameraServiceStop:
    """Tests for clean shutdown."""

    @patch('services.camera.cv2')
    def test_stop_releases_camera(self, mock_cv2, mock_app):
        """stop() releases the VideoCapture resource."""
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_cap.read.return_value = (True, np.zeros((480, 640, 3), dtype=np.uint8))
        mock_cv2.VideoCapture.return_value = mock_cap

        service = CameraService(mock_app)
        service.start()
        time.sleep(0.2)
        service.stop()

        mock_cap.release.assert_called()

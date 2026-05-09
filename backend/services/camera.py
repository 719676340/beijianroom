"""Camera capture service with auto-reconnect and MJPEG streaming.

Manages OpenCV camera capture in a dedicated daemon thread. Provides frames
via get_frame() and generates MJPEG stream via generate_mjpeg_stream().

Thread architecture:
- _capture_thread: daemon thread that continuously reads frames from camera
- _latest_frame: threading.Lock-protected numpy array (latest captured frame)
- Auto-reconnect: when VideoCapture.read() fails, releases camera and retries
  after CAMERA_RECONNECT_INTERVAL seconds

Decisions referenced:
- D-01: USB camera capture via OpenCV
- D-02: Camera parameters from external config.json
- D-03: Auto-reconnect on camera disconnect
"""
import threading
import time

import cv2


class CameraService:
    """Manages OpenCV camera capture with auto-reconnect.

    Runs camera capture in a dedicated daemon thread. Provides frames
    via get_frame() and generates MJPEG stream via generate_mjpeg_stream().

    Thread architecture:
    - _capture_thread: daemon thread that continuously reads frames from camera
    - _latest_frame: threading.Lock-protected numpy array (latest captured frame)
    - Auto-reconnect: when VideoCapture.read() fails, releases camera and retries
      after CAMERA_RECONNECT_INTERVAL seconds
    """

    def __init__(self, app=None):
        self._cap = None
        self._latest_frame = None
        self._frame_lock = threading.Lock()
        self._running = False
        self._connected = False
        self._thread = None
        self._config = {}
        if app:
            self.init_app(app)

    def init_app(self, app):
        """Load camera config from Flask app config."""
        self._config = {
            'device_index': app.config.get('CAMERA_DEVICE_INDEX', 0),
            'width': app.config.get('CAMERA_WIDTH', 1280),
            'height': app.config.get('CAMERA_HEIGHT', 720),
            'fps': app.config.get('CAMERA_FPS', 15),
            'jpeg_quality': app.config.get('CAMERA_JPEG_QUALITY', 80),
            'reconnect_interval': app.config.get('CAMERA_RECONNECT_INTERVAL', 3),
            'max_reconnect_attempts': app.config.get('CAMERA_MAX_RECONNECT_ATTEMPTS', 0),
        }

    def start(self):
        """Start the camera capture daemon thread."""
        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop the capture thread and release camera."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        if self._cap and self._cap.isOpened():
            self._cap.release()

    @property
    def is_connected(self):
        """Whether the camera is currently connected and providing frames."""
        return self._connected

    def get_frame(self):
        """Return the latest captured frame as a numpy array, or None."""
        with self._frame_lock:
            return self._latest_frame

    def generate_mjpeg_stream(self):
        """Generator yielding MJPEG frames in multipart/x-mixed-replace format.

        Each frame is formatted as:
        --frame\r\n
        Content-Type: image/jpeg\r\n
        Content-Length: <len>\r\n
        \r\n
        <jpeg bytes>\r\n

        Yields bytes suitable for Flask Response(mimetype='multipart/x-mixed-replace').
        """
        while self._running:
            frame = self.get_frame()
            if frame is not None:
                _, jpeg_data = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, self._config.get('jpeg_quality', 80)])
                jpeg_bytes = jpeg_data.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n'
                       b'Content-Length: ' + str(len(jpeg_bytes)).encode() + b'\r\n'
                       b'\r\n' + jpeg_bytes + b'\r\n')
            time.sleep(1.0 / max(self._config.get('fps', 15), 1))

    def _capture_loop(self):
        """Main capture loop running in daemon thread.

        Continuously reads frames. On failure, releases camera and retries
        after reconnect_interval seconds. Implements D-01 (USB capture),
        D-03 (auto-reconnect).
        """
        attempts = 0
        max_attempts = self._config.get('max_reconnect_attempts', 0)
        interval = self._config.get('reconnect_interval', 3)

        while self._running:
            if self._cap is None or not self._cap.isOpened():
                try:
                    self._cap = cv2.VideoCapture(self._config['device_index'])
                    if self._cap.isOpened():
                        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._config['width'])
                        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._config['height'])
                        self._connected = True
                        attempts = 0
                    else:
                        self._cap.release()
                        self._cap = None
                        self._connected = False
                        attempts += 1
                except Exception:
                    self._connected = False
                    attempts += 1

                if not self._connected:
                    if max_attempts > 0 and attempts >= max_attempts:
                        break
                    time.sleep(interval)
                    continue

            ret, frame = self._cap.read()
            if ret:
                with self._frame_lock:
                    self._latest_frame = frame
                time.sleep(1.0 / max(self._config.get('fps', 15), 1))
            else:
                self._connected = False
                if self._cap:
                    self._cap.release()
                    self._cap = None
                attempts += 1
                if max_attempts > 0 and attempts >= max_attempts:
                    break
                time.sleep(interval)


# Module-level singleton
_camera_service = None


def get_camera_service():
    """Get the global CameraService instance."""
    return _camera_service


def init_camera_service(app):
    """Initialize and start the global CameraService."""
    global _camera_service
    _camera_service = CameraService(app)
    _camera_service.start()
    return _camera_service

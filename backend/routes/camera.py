"""Camera streaming API routes.

Provides MJPEG video stream endpoint for real-time camera display.
The stream uses multipart/x-mixed-replace protocol -- browser renders
via a simple <img> tag, zero JavaScript for the video layer.

Decisions referenced:
- D-01: USB camera capture via OpenCV
- D-03: Auto-reconnect on camera disconnect
- D-04: Camera errors do not crash the app
"""
from flask import Blueprint, Response

from routes.auth import login_required
from services.camera import get_camera_service

camera_bp = Blueprint('camera', __name__, url_prefix='/api/camera')


@camera_bp.route('/stream')
@login_required
def stream():
    """MJPEG video stream endpoint.

    Returns a streaming response with multipart/x-mixed-replace content type.
    Browser renders this as a continuously updating image via <img src="/api/camera/stream">.

    Protected by login_required -- only authenticated users can view the camera.
    """
    camera = get_camera_service()

    def generate():
        if camera is None:
            # Camera service not initialized -- yield a static error frame
            import cv2
            import numpy as np
            error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(error_frame, 'Camera service not available', (50, 240),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            _, jpeg = cv2.imencode('.jpg', error_frame)
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n'
                   b'Content-Length: ' + str(len(jpeg)).encode() + b'\r\n'
                   b'\r\n' + jpeg.tobytes() + b'\r\n')
            return

        yield from camera.generate_mjpeg_stream()

    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')


@camera_bp.route('/login-stream')
def login_stream():
    """MJPEG video stream for login page (no auth required).

    Provides camera feed for face recognition login page.
    Unlike /stream, this endpoint does not require @login_required
    because the user is not yet authenticated.

    Returns same MJPEG streaming response as /stream.
    """
    camera = get_camera_service()

    def generate():
        if camera is None:
            # Camera service not initialized -- yield a static error frame
            import cv2
            import numpy as np
            error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(error_frame, 'Camera service not available', (50, 240),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            _, jpeg = cv2.imencode('.jpg', error_frame)
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n'
                   b'Content-Length: ' + str(len(jpeg)).encode() + b'\r\n'
                   b'\r\n' + jpeg.tobytes() + b'\r\n')
            return

        yield from camera.generate_mjpeg_stream()

    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')

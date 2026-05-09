"""Detection SSE streaming API routes.

Provides Server-Sent Events endpoint for real-time detection results.
MJPEG handles video stream; SSE handles detection metadata (class,
confidence, bounding box) as structured JSON events.

Decisions referenced:
- SSE chosen over WebSocket for simplicity (server push, no back-channel needed)
- stream_with_context preserves Flask session during long-lived SSE connection
"""
import json
import time

from flask import Blueprint, Response, stream_with_context

from routes.auth import login_required
from services.camera import get_camera_service
from services.detector import get_detector_service

detection_bp = Blueprint('detection', __name__, url_prefix='/api/detection')


@detection_bp.route('/stream')
@login_required
def detection_stream():
    """SSE detection result stream endpoint.

    Yields named events:
    - 'detection': JSON payload with detections array and timestamp
    - 'heartbeat': empty keep-alive event when no detections

    Protected by login_required -- only authenticated users receive detections.
    """
    def generate():
        detector = get_detector_service()
        camera = get_camera_service()

        while True:
            if detector is None:
                yield "event: error\ndata: {\"message\": \"Detector not available\"}\n\n"
                break

            frame = camera.get_frame() if camera else None
            results = detector.detect(frame)

            if results:
                payload = json.dumps({
                    'detections': [r.to_dict() for r in results],
                    'timestamp': time.time(),
                }, ensure_ascii=False)
                yield f"event: detection\ndata: {payload}\n\n"
            else:
                yield "event: heartbeat\ndata: {}\n\n"

            time.sleep(0.1)

    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no',
        }
    )

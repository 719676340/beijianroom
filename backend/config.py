import json
import os
from datetime import timedelta


def _load_camera_config():
    """Load camera configuration from config.json.

    Reads config.json from the same directory as this module.
    If the file doesn't exist, returns defaults.

    Returns:
        dict: Camera configuration with keys: device_index, width, height,
              fps, jpeg_quality, reconnect_interval, max_reconnect_attempts.
    """
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    defaults = {
        'device_index': 0,
        'width': 1280,
        'height': 720,
        'fps': 15,
        'jpeg_quality': 80,
        'reconnect_interval': 3,
        'max_reconnect_attempts': 0,
    }

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        camera_cfg = data.get('camera', {})
        # Merge: config.json values override defaults
        return {**defaults, **camera_cfg}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return defaults


def _load_detection_config():
    """Load detection configuration from config.json.

    Reads config.json from the same directory as this module.
    If the file doesn't exist or detection section is missing, returns defaults.

    Returns:
        dict: Detection configuration with keys: mode, min_interval,
              max_interval, classes.
    """
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    defaults = {
        'mode': 'mock',
        'model_path': 'instance/models/yolo11n.pt',
        'conf_threshold': 0.5,
        'min_interval': 1.0,
        'max_interval': 3.0,
        'classes': {},
    }

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        detection_cfg = data.get('detection', {})
        # Merge: config.json values override defaults
        result = {**defaults, **detection_cfg}
        # Convert string keys in classes to int (JSON only has string keys)
        if 'classes' in detection_cfg:
            result['classes'] = {int(k): v for k, v in detection_cfg['classes'].items()}
        return result
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return defaults


_FACE_RECOGNITION_CONFIG = None


def _load_face_recognition_config():
    """Load face recognition configuration from config.json.

    Reads config.json from the same directory as this module.
    If the file doesn't exist or face_recognition section is missing, returns defaults.

    Returns:
        dict: Face recognition configuration with keys: tolerance.
    """
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    defaults = {
        'tolerance': 0.6,
    }

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        face_recognition_cfg = data.get('face_recognition', {})
        return {**defaults, **face_recognition_cfg}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return defaults


_CAMERA_CONFIG = _load_camera_config()
_DETECTION_CONFIG = _load_detection_config()
_FACE_RECOGNITION_CONFIG = _load_face_recognition_config()


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'instance', 'app.db')
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)

    # Camera settings loaded from config.json (D-02)
    CAMERA_DEVICE_INDEX = _CAMERA_CONFIG['device_index']
    CAMERA_WIDTH = _CAMERA_CONFIG['width']
    CAMERA_HEIGHT = _CAMERA_CONFIG['height']
    CAMERA_FPS = _CAMERA_CONFIG['fps']
    CAMERA_JPEG_QUALITY = _CAMERA_CONFIG['jpeg_quality']
    CAMERA_RECONNECT_INTERVAL = _CAMERA_CONFIG['reconnect_interval']
    CAMERA_MAX_RECONNECT_ATTEMPTS = _CAMERA_CONFIG['max_reconnect_attempts']

    # Detection settings loaded from config.json
    DETECTOR_MODE = _DETECTION_CONFIG['mode']
    DETECTOR_MODEL_PATH = os.path.join(os.path.dirname(__file__), _DETECTION_CONFIG['model_path'])
    DETECTOR_CONF_THRESHOLD = _DETECTION_CONFIG['conf_threshold']
    DETECTOR_MIN_INTERVAL = _DETECTION_CONFIG['min_interval']
    DETECTOR_MAX_INTERVAL = _DETECTION_CONFIG['max_interval']
    DETECTOR_CLASSES = _DETECTION_CONFIG['classes']

    # Face recognition settings loaded from config.json
    FACE_RECOGNITION_TOLERANCE = _FACE_RECOGNITION_CONFIG['tolerance']
    FACE_RECOGNITION_FACES_DIR = os.path.join(os.path.dirname(__file__), 'instance', 'faces')

    # File upload limit: 200MB (D-09)
    MAX_CONTENT_LENGTH = 200 * 1024 * 1024

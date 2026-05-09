"""Detector service with abstract base class and mock implementation.

Provides BaseDetector ABC for YOLO-identical interface, MockDetector for
development/testing, and DetectionResult dataclass for structured results.

Singleton pattern matches services/camera.py:
- get_detector_service(): returns global detector instance
- init_detector_service(app): creates and stores detector from app config

Decisions referenced:
- Mock detector has API-identical interface for future YOLO swap
- Detection config loaded from config.json with sensible defaults
"""
import os
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional

import numpy as np


@dataclass
class DetectionResult:
    """Single detection result from object detector.

    Attributes:
        class_id: Numeric class identifier.
        class_name: Human-readable class name (Chinese).
        confidence: Detection confidence in [0.0, 1.0].
        bbox: Bounding box as [x1, y1, x2, y2] pixel coordinates.
    """
    class_id: int
    class_name: str
    confidence: float
    bbox: list

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


class BaseDetector(ABC):
    """Abstract base class for object detectors.

    Enforces a consistent interface so that MockDetector and future
    YOLO detector are interchangeable.
    """

    @abstractmethod
    def detect(self, frame: Optional[np.ndarray] = None) -> List[DetectionResult]:
        """Run detection on a video frame.

        Args:
            frame: numpy array (H, W, C) BGR image, or None for mock.

        Returns:
            List of DetectionResult, may be empty.
        """
        ...

    @abstractmethod
    def get_classes(self) -> Dict[int, str]:
        """Return mapping of class_id -> class_name.

        Returns:
            Dict mapping integer class IDs to Chinese class names.
        """
        ...


class MockDetector(BaseDetector):
    """Mock detector that returns random spare-part detections.

    Simulates real detection for development and testing. Returns
    random class, confidence (0.7-0.99), and bounding box within
    a 640x480 frame.

    Classes are loaded from the yolo_class_mappings database table.
    If no classes are configured (empty DB), the mock detector returns
    empty detections rather than using hardcoded defaults.

    Args:
        min_interval: Minimum seconds between non-empty detections.
        max_interval: Maximum seconds for random interval (unused currently).
        classes: Class mapping dict. If None, defaults to empty dict.
    """

    def __init__(self, min_interval: float = 1.0, max_interval: float = 3.0,
                 classes: Optional[Dict[int, str]] = None,
                 frame_width: int = 640, frame_height: int = 480):
        self._classes = classes if classes is not None else {}
        self._min_interval = min_interval
        self._max_interval = max_interval
        self._frame_width = frame_width
        self._frame_height = frame_height
        self._last_detect_time: float = 0.0

    def detect(self, frame: Optional[np.ndarray] = None) -> List[DetectionResult]:
        """Return a random detection or empty list.

        Respects min_interval: if called again within min_interval seconds
        of the last non-empty detection, returns [].

        There is a 30% chance of returning [] to simulate no-detection frames.
        """
        now = time.time()
        elapsed = now - self._last_detect_time

        # Enforce minimum interval between detections
        if elapsed < self._min_interval:
            return []

        # 30% chance of no detection
        if random.random() < 0.3:
            return []

        # No classes configured - return empty
        if not self._classes:
            return []

        # Pick a random class
        class_id = random.choice(list(self._classes.keys()))
        class_name = self._classes[class_id]
        confidence = round(random.uniform(0.7, 0.99), 2)

        # Random bounding box within frame dimensions
        x1 = random.randint(10, self._frame_width // 2)
        y1 = random.randint(10, self._frame_height // 2)
        x2 = random.randint(x1 + 50, self._frame_width - 10)
        y2 = random.randint(y1 + 50, self._frame_height - 10)
        bbox = [x1, y1, x2, y2]

        self._last_detect_time = now

        return [DetectionResult(
            class_id=class_id,
            class_name=class_name,
            confidence=confidence,
            bbox=bbox,
        )]

    def get_classes(self) -> Dict[int, str]:
        """Return a copy of the class mapping."""
        return dict(self._classes)


class YoloDetector(BaseDetector):
    """Real YOLO detector using Ultralytics.

    Args:
        model_path: Path to .pt model file.
        classes: Dict mapping int class_id to str class_name.
        conf_threshold: Confidence threshold for detections (default 0.5).
    """

    def __init__(self, model_path: str, classes: Dict[int, str],
                 conf_threshold: float = 0.5):
        # Lazy import to avoid startup crash if ultralytics not installed
        from ultralytics import YOLO
        self._model = YOLO(model_path)
        self._classes = classes
        self._conf_threshold = conf_threshold

    def detect(self, frame: Optional[np.ndarray] = None) -> List[DetectionResult]:
        if frame is None:
            return []
        results = self._model.predict(frame, conf=self._conf_threshold, verbose=False)
        detections = []
        for r in results:
            for box in r.boxes:
                class_id = int(box.cls[0])
                class_name = self._classes.get(class_id, f"未知({class_id})")
                confidence = float(box.conf[0])
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                detections.append(DetectionResult(
                    class_id=class_id,
                    class_name=class_name,
                    confidence=round(confidence, 2),
                    bbox=[int(x1), int(y1), int(x2), int(y2)],
                ))
        return detections

    def get_classes(self) -> Dict[int, str]:
        return dict(self._classes)

    def reload_classes(self, db):
        """Reload class mappings from database.

        Call this after batch_save_mappings() updates the DB
        so the detector picks up the new mappings without
        reloading the YOLO model.

        Args:
            db: A sqlite3 connection with row_factory set.
        """
        from models.yolo_class_mapping import find_all
        mappings = find_all(db)
        self._classes = {m['yolo_class_id']: m['category_name'] for m in mappings} if mappings else {}


# Module-level singleton (matches services/camera.py pattern)
_detector_service = None


def get_detector_service():
    """Get the global detector instance."""
    return _detector_service


def init_detector_service(app):
    """Initialize and store the global detector from Flask app config.

    Creates a MockDetector when DETECTOR_MODE is 'mock'.
    Classes are loaded from yolo_class_mappings table (per D-01).
    If the table is empty, MockDetector will have no classes and return
    empty detections until a YOLO model is uploaded.
    """
    global _detector_service

    mode = app.config.get('DETECTOR_MODE', 'mock')
    min_interval = app.config.get('DETECTOR_MIN_INTERVAL', 1.0)
    max_interval = app.config.get('DETECTOR_MAX_INTERVAL', 3.0)
    frame_width = app.config.get('CAMERA_WIDTH', 640)
    frame_height = app.config.get('CAMERA_HEIGHT', 480)

    # Load classes from database (D-01: yolo_class_mappings table)
    classes = None
    try:
        from models.init_db import get_db
        from models.yolo_class_mapping import find_all
        with app.app_context():
            db = get_db()
            mappings = find_all(db)
            if mappings:
                classes = {m['yolo_class_id']: m['category_name'] for m in mappings}
    except Exception:
        # If DB read fails, MockDetector will have empty classes
        pass

    if mode == 'mock':
        _detector_service = MockDetector(
            min_interval=min_interval,
            max_interval=max_interval,
            classes=classes,
            frame_width=frame_width,
            frame_height=frame_height,
        )
    elif mode == 'yolo':
        model_path = app.config.get('DETECTOR_MODEL_PATH')
        if not model_path or not os.path.isfile(model_path):
            raise FileNotFoundError(
                f"YOLO model file not found: {model_path}. "
                "Place a .pt model at the configured model_path."
            )
        conf_threshold = app.config.get('DETECTOR_CONF_THRESHOLD', 0.5)
        if not classes:
            classes = app.config.get('DETECTOR_CLASSES', {})
        _detector_service = YoloDetector(
            model_path=model_path,
            classes=classes,
            conf_threshold=conf_threshold,
        )
    else:
        raise ValueError(f"Unknown detector mode: {mode}")

    return _detector_service


def _update_config_detection_mode(mode: str):
    """Update detection mode in config.json for persistence across restarts.

    Args:
        mode: 'mock' or 'yolo'
    """
    import json
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    data.setdefault('detection', {})['mode'] = mode
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def switch_to_yolo(model_path: str, db):
    """Switch global detector from Mock to YOLO.

    Loads classes from yolo_class_mappings DB table and creates a YoloDetector.

    Args:
        model_path: Path to .pt model file.
        db: Database connection.

    Returns:
        The new YoloDetector instance.
    """
    global _detector_service
    from models.yolo_class_mapping import find_all
    mappings = find_all(db)
    classes = {m['yolo_class_id']: m['category_name'] for m in mappings} if mappings else {}
    _detector_service = YoloDetector(model_path, classes)
    _update_config_detection_mode('yolo')
    return _detector_service


def switch_to_mock(db, frame_width=640, frame_height=480):
    """Switch global detector back to Mock.

    Args:
        db: Database connection.
        frame_width: Frame width for MockDetector.
        frame_height: Frame height for MockDetector.

    Returns:
        The new MockDetector instance.
    """
    global _detector_service
    from models.yolo_class_mapping import find_all
    mappings = find_all(db)
    classes = {m['yolo_class_id']: m['category_name'] for m in mappings} if mappings else None
    _detector_service = MockDetector(
        classes=classes,
        frame_width=frame_width,
        frame_height=frame_height,
    )
    _update_config_detection_mode('mock')
    return _detector_service

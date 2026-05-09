"""Face recognition service for employee auto-login.

Loads employee face photos from instance/faces/ directory at startup,
computes 128-d face encodings using face_recognition library (dlib),
and provides recognize() method for matching camera frames.

Singleton pattern matches services/camera.py and services/detector.py.

Decisions referenced:
- D-05: 证件照文件夹批量导入
- D-06: 文件名编码工号 (格式: 工号_姓名.jpg)
- D-07: 固定目录 + 启动加载，不持久化编码到数据库
- D-08: face_recognition 库 (基于 dlib)
- D-09: 默认置信度阈值 0.6
- D-10: 多人场景取最大人脸
"""
import os
import logging

import face_recognition
import numpy as np

logger = logging.getLogger(__name__)


class FaceRecognitionService:
    """Singleton service for face recognition login.

    Loads employee face photos from instance/faces/ at startup,
    computes 128-d encodings, and provides recognize() for matching.
    """

    def __init__(self, faces_dir, tolerance=0.6):
        self._tolerance = tolerance
        self._known_encodings = []   # List of 128-d numpy arrays
        self._known_employee_ids = []  # Parallel list of employee_id strings
        self._load_faces(faces_dir)

    def _load_faces(self, faces_dir):
        """Scan directory for face photos, compute encodings.

        Filename format per D-06: 工号_姓名.jpg (e.g. 10001_张三.jpg)
        Employee ID is extracted from the part before the first underscore.
        """
        if not os.path.isdir(faces_dir):
            logger.warning(f"instance/faces/ 目录不存在，人脸识别功能不可用。路径: {faces_dir}")
            return

        files = sorted(os.listdir(faces_dir))
        image_files = [f for f in files if f.lower().endswith(('.jpg', '.jpeg', '.png'))]

        if not image_files:
            logger.warning("instance/faces/ 目录为空或不存在，人脸识别功能不可用")
            return

        for filename in image_files:
            # Parse filename: "10001_张三.jpg" -> employee_id = "10001"
            employee_id = filename.split('_')[0]
            filepath = os.path.join(faces_dir, filename)
            try:
                image = face_recognition.load_image_file(filepath)
                encodings = face_recognition.face_encodings(image, num_jitters=1)
                if encodings:
                    self._known_encodings.append(encodings[0])
                    self._known_employee_ids.append(employee_id)
                    logger.info(f"已加载人脸: {filename} -> 工号 {employee_id}")
                else:
                    logger.warning(f"无法加载 {filename} 中的人脸: 未检测到人脸")
            except Exception as e:
                logger.warning(f"无法加载 {filename} 中的人脸: {e}")

        logger.info(f"人脸识别服务已初始化: 加载 {len(self._known_encodings)} 个人脸编码")

    @property
    def known_count(self):
        """Number of loaded face encodings."""
        return len(self._known_encodings)

    def recognize(self, frame_rgb):
        """Recognize the largest face in an RGB numpy array.

        Implements D-10: selects largest face by bounding box area.
        Implements D-09: tolerance=0.6 default.

        Args:
            frame_rgb: numpy array (H, W, 3) in RGB format.

        Returns:
            employee_id string if matched, None otherwise.
        """
        if not self._known_encodings:
            return None

        # Step 1: Find face locations using HOG detector
        face_locations = face_recognition.face_locations(frame_rgb, model='hog')
        if not face_locations:
            return None

        # Step 2: D-10 -- Select largest face by bounding box area
        # face_locations format: [(top, right, bottom, left), ...]
        areas = [(b - t) * (r - l) for t, r, b, l in face_locations]
        largest_idx = areas.index(max(areas))
        largest_location = [face_locations[largest_idx]]

        # Step 3: Encode only the largest face
        # Use ascontiguousarray for dlib pybind11 compatibility
        contiguous_frame = np.ascontiguousarray(frame_rgb)
        encodings = face_recognition.face_encodings(
            contiguous_frame,
            known_face_locations=largest_location,
            num_jitters=1,
        )
        if not encodings:
            return None

        # Step 4: Compare against known faces with tolerance from config (D-09)
        matches = face_recognition.compare_faces(
            self._known_encodings,
            encodings[0],
            tolerance=self._tolerance
        )

        if True in matches:
            return self._known_employee_ids[matches.index(True)]
        return None


# Module-level singleton (matches services/camera.py, services/detector.py pattern)
_face_service = None


def get_face_service():
    """Get the global FaceRecognitionService instance."""
    return _face_service


def init_face_service(app):
    """Initialize the global FaceRecognitionService from Flask app config.

    Reads FACE_RECOGNITION_TOLERANCE and faces directory path from app config.
    Called from create_app() alongside init_camera_service() and init_detector_service().
    """
    global _face_service
    faces_dir = app.config.get(
        'FACE_RECOGNITION_FACES_DIR',
        os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance', 'faces')
    )
    tolerance = app.config.get('FACE_RECOGNITION_TOLERANCE', 0.6)
    _face_service = FaceRecognitionService(faces_dir, tolerance)
    return _face_service

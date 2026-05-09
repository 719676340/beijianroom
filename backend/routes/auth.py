"""Authentication API routes.

Provides login, logout, and current-user endpoints for the employee
authentication flow. Uses Flask's built-in signed cookie session with
a custom @login_required decorator.

Decisions referenced:
- D-07: 5-digit numeric employee ID format
- D-08: Auto-logout enabled
- D-09: 30-minute session timeout (via PERMANENT_SESSION_LIFETIME)
"""
from functools import wraps
import base64

import cv2
import numpy as np

from flask import Blueprint, request, session, jsonify

from models.employee import find_by_employee_id, find_by_id
from models.init_db import get_db
from services.face_recognition import get_face_service
from services.shift_schedule import get_shift_info

auth_bp = Blueprint('auth', __name__, url_prefix='/api')


def login_required(f):
    """Decorator that requires a valid session with employee_id.

    Returns 401 JSON response if not logged in.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'employee_id' not in session:
            return jsonify({'error': '未登录，请重新登录'}), 401
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorator that requires the logged-in user to have admin role.

    Returns 403 JSON response if not admin.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'employee_id' not in session:
            return jsonify({'error': '未登录，请重新登录'}), 401
        employee = find_by_id(session['employee_id'], get_db())
        if not employee or employee.get('role') != 'admin':
            return jsonify({'error': '需要管理员权限'}), 403
        return f(*args, **kwargs)
    return decorated_function


@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate employee by 5-digit ID.

    Request body: {"employee_id": "10001"}
    Returns: {"employee": {...}, "shift_info": {...}}
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': '请输入工号'}), 400

    employee_id = str(data.get('employee_id', '')).strip()

    # Validate format: exactly 5 digits
    if not employee_id or len(employee_id) != 5 or not employee_id.isdigit():
        return jsonify({'error': '请输入正确的5位工号'}), 400

    # Lookup employee
    employee = find_by_employee_id(employee_id, get_db())
    if not employee:
        return jsonify({'error': '工号不存在，请联系管理员'}), 404

    # Set session
    session['employee_id'] = employee['id']
    session.permanent = True  # Use PERMANENT_SESSION_LIFETIME for timeout

    # Get current shift info
    class_name, shift_name = get_shift_info()

    return jsonify({
        'employee': {
            'id': employee['id'],
            'name': employee['name'],
            'employee_id': employee['employee_id'],
            'role': employee['role'],
        },
        'shift_info': {
            'class_name': class_name,
            'shift_name': shift_name,
        }
    })


@auth_bp.route('/face-recognize', methods=['POST'])
def face_recognize():
    """Recognize employee face from camera frame and auto-login.

    Accepts a base64-encoded JPEG image from the frontend canvas capture.
    Decodes the image, runs face recognition, and if a match is found,
    sets the session and returns the same format as /api/login.

    Request body: {"image": "data:image/jpeg;base64,..."}
    Returns: {"employee": {...}, "shift_info": {...}} or {"match": false}

    Per D-03: Auto-login on match (no confirmation needed).
    Per D-04: Silent failure -- no error displayed on recognition failure.
    """
    face_service = get_face_service()
    if face_service is None or face_service.known_count == 0:
        # Service not initialized or no faces loaded -- silent failure
        return jsonify({'match': False})

    data = request.get_json(silent=True)
    if not data or not data.get('image'):
        return jsonify({'match': False})

    try:
        # Decode base64 image from frontend canvas
        image_data = data['image']
        if ',' in image_data:
            # Strip data URL prefix: "data:image/jpeg;base64,..."
            image_data = image_data.split(',', 1)[1]
        image_bytes = base64.b64decode(image_data)
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame_bgr is None:
            return jsonify({'match': False})

        # Convert BGR (OpenCV) to RGB (face_recognition) -- Pitfall 1 from research
        frame_rgb = frame_bgr[:, :, ::-1]

        # Run face recognition
        employee_id = face_service.recognize(frame_rgb)
        if not employee_id:
            return jsonify({'match': False})

        # Look up employee by parsed employee_id
        employee = find_by_employee_id(employee_id, get_db())
        if not employee:
            return jsonify({'match': False})

        # Set session (same as /api/login)
        session['employee_id'] = employee['id']
        session.permanent = True

        # Return same format as /api/login
        class_name, shift_name = get_shift_info()
        return jsonify({
            'match': True,
            'employee': {
                'id': employee['id'],
                'name': employee['name'],
                'employee_id': employee['employee_id'],
                'role': employee['role'],
            },
            'shift_info': {
                'class_name': class_name,
                'shift_name': shift_name,
            }
        })
    except Exception:
        # Silent failure per D-04 -- any error returns match=false
        return jsonify({'match': False})


@auth_bp.route('/me', methods=['GET'])
@login_required
def get_current_user():
    """Return current logged-in employee info and shift info.

    Requires valid session.
    Returns: {"employee": {...}, "shift_info": {...}}
    """
    employee_id = session['employee_id']
    employee = find_by_id(employee_id, get_db())

    class_name, shift_name = get_shift_info()

    return jsonify({
        'employee': {
            'id': employee['id'],
            'name': employee['name'],
            'employee_id': employee['employee_id'],
            'role': employee['role'],
        },
        'shift_info': {
            'class_name': class_name,
            'shift_name': shift_name,
        }
    })


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Clear the current session and log out.

    Requires valid session.
    Returns: {"message": "已注销"}
    """
    session.clear()
    return jsonify({'message': '已注销'})

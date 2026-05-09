"""Photo serving route for requisition evidence photos."""

import os

from flask import Blueprint, send_from_directory, current_app

from routes.auth import login_required

photo_bp = Blueprint('photo', __name__, url_prefix='/api/photos')


@photo_bp.route('/<filename>', methods=['GET'])
@login_required
def get_photo(filename):
    """Serve a watermarked photo from the instance/photos directory."""
    instance_dir = os.path.dirname(current_app.config['DATABASE_PATH'])
    photo_dir = os.path.join(instance_dir, 'photos')
    return send_from_directory(photo_dir, filename)

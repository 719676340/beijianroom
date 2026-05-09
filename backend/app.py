from flask import Flask

from config import Config
from models.init_db import init_db
from seed import seed_employees, seed_spare_parts, seed_yolo_class_mappings
from services.camera import init_camera_service
from services.detector import init_detector_service
from services.face_recognition import init_face_service


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    init_db(app)

    # Register blueprints
    from routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    from routes.camera import camera_bp
    app.register_blueprint(camera_bp)

    from routes.detection import detection_bp
    app.register_blueprint(detection_bp)

    from routes.spare_part import spare_part_bp
    app.register_blueprint(spare_part_bp)

    from routes.requisition import requisition_bp
    app.register_blueprint(requisition_bp)

    from routes.inventory import inventory_bp
    app.register_blueprint(inventory_bp)

    from routes.photo import photo_bp
    app.register_blueprint(photo_bp)

    from routes.yolo_mapping import yolo_mapping_bp
    app.register_blueprint(yolo_mapping_bp)

    from routes.model_upload import model_upload_bp
    app.register_blueprint(model_upload_bp)

    from routes.shift_calendar import shift_calendar_bp
    app.register_blueprint(shift_calendar_bp)

    # Initialize camera service (starts capture thread)
    init_camera_service(app)

    # Initialize detector service
    init_detector_service(app)

    # Initialize face recognition service (loads face photos from instance/faces/)
    init_face_service(app)

    return app


if __name__ == '__main__':
    seed_employees()
    seed_spare_parts()
    seed_yolo_class_mappings()
    create_app().run(debug=True)

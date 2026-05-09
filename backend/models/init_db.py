import os
import sqlite3

from flask import g, current_app


def get_db(db_path=None):
    """Get a database connection for the current request.

    If db_path is not provided, uses Config.DATABASE_PATH.
    Connection is cached on Flask's g object for request-level reuse.
    """
    if db_path is None:
        db_path = current_app.config['DATABASE_PATH']

    if 'db' not in g:
        g.db = sqlite3.connect(
            db_path,
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row

    return g.db


def init_db(app):
    """Initialize the database: create instance directory and tables."""
    db_path = app.config['DATABASE_PATH']

    # Ensure instance directory exists
    instance_dir = os.path.dirname(db_path)
    if instance_dir:
        os.makedirs(instance_dir, exist_ok=True)
        os.makedirs(os.path.join(instance_dir, 'photos'), exist_ok=True)

    # Register teardown handler to close DB connection
    @app.teardown_appcontext
    def close_db(exception):
        db = g.pop('db', None)
        if db is not None:
            db.close()

    # Create tables
    with app.app_context():
        db = get_db()
        db.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT (datetime('now','localtime'))
            );
        ''')
        db.execute('''
            CREATE TABLE IF NOT EXISTS spare_parts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                model_name TEXT NOT NULL,
                spec TEXT DEFAULT '',
                stock_qty INTEGER NOT NULL DEFAULT 0,
                safety_stock INTEGER NOT NULL DEFAULT 5,
                created_at TIMESTAMP DEFAULT (datetime('now','localtime'))
            );
        ''')
        db.execute('''
            CREATE TABLE IF NOT EXISTS requisitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                spare_part_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity != 0),
                photo_path TEXT NOT NULL,
                class_name TEXT NOT NULL,
                shift_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (employee_id) REFERENCES employees(id),
                FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id)
            );
        ''')
        db.execute('''
            CREATE TABLE IF NOT EXISTS low_stock_warnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                spare_part_id INTEGER NOT NULL,
                model_name TEXT NOT NULL,
                category TEXT NOT NULL,
                stock_qty INTEGER NOT NULL,
                safety_stock INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id)
            );
        ''')
        # INV-04: Add action_type column for adjustment records (Phase 9)
        # Only runs if column doesn't exist (idempotent via try/except)
        try:
            db.execute("ALTER TABLE requisitions ADD COLUMN action_type TEXT DEFAULT 'requisition'")
        except Exception:
            pass  # Column already exists

        # UI-05: Add role column for admin/operator separation
        try:
            db.execute("ALTER TABLE employees ADD COLUMN role TEXT NOT NULL DEFAULT 'operator'")
        except Exception:
            pass  # Column already exists

        # Phase 12: yolo_class_mappings table for YOLO ID -> category name mapping
        try:
            db.execute('''
                CREATE TABLE IF NOT EXISTS yolo_class_mappings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    yolo_class_id INTEGER NOT NULL UNIQUE,
                    category_name TEXT NOT NULL
                );
            ''')
        except Exception:
            pass  # Table already exists

        # Shift calendar: manual shift class assignments per day
        try:
            db.execute('''
                CREATE TABLE IF NOT EXISTS shift_calendar (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    year INTEGER NOT NULL,
                    month INTEGER NOT NULL,
                    day INTEGER NOT NULL,
                    shift_name TEXT NOT NULL,
                    class_name TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT (datetime('now','localtime')),
                    UNIQUE(year, month, day, shift_name)
                );
            ''')
        except Exception:
            pass  # Table already exists

        db.commit()

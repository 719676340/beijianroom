import os
import sqlite3
import tempfile

import pytest

from app import create_app
from config import Config


class TestConfig(Config):
    """Test configuration using a temporary database file."""
    TESTING = True
    SECRET_KEY = 'test-secret-key'


@pytest.fixture()
def app():
    """Create a Flask app with a temporary SQLite database."""
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    TestConfig.DATABASE_PATH = db_path

    app = create_app(TestConfig)
    yield app

    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture()
def client(app):
    """Create a test client for the Flask app."""
    return app.test_client()


@pytest.fixture()
def db(app):
    """Get a database connection for direct SQL assertions."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    database = get_db()
    yield database
    ctx.pop()


@pytest.fixture()
def seed_db(app):
    """Insert 3 test employees and return the db connection."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    database = get_db()
    database.executemany(
        'INSERT INTO employees (employee_id, name) VALUES (?, ?)',
        [
            ('10001', '张三'),
            ('10002', '李四'),
            ('10003', '王五'),
        ]
    )
    database.commit()
    yield database
    ctx.pop()


@pytest.fixture()
def seed_spare_parts(app):
    """Insert 3 test spare part models for 切刀类 and return the db connection."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    database = get_db()
    database.executemany(
        'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) VALUES (?, ?, ?, ?, ?)',
        [
            ('切刀类', '上切刀', 'ZL25-01', 20, 5),
            ('切刀类', '下切刀', 'ZL25-02', 15, 5),
            ('切刀类', '分切刀', 'ZL25-03', 10, 3),
        ]
    )
    database.commit()
    yield database
    ctx.pop()


@pytest.fixture()
def seed_requisitions(app):
    """Insert 3 employees, 5 spare parts, and 10 requisitions for history testing."""
    ctx = app.app_context()
    ctx.push()
    from models.init_db import get_db
    database = get_db()

    # 3 employees
    database.executemany(
        'INSERT INTO employees (employee_id, name) VALUES (?, ?)',
        [
            ('10001', '张三'),
            ('10002', '李四'),
            ('10003', '王五'),
        ]
    )

    # 5 spare parts across 3 categories
    database.executemany(
        'INSERT INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) VALUES (?, ?, ?, ?, ?)',
        [
            ('切刀类', '上切刀', 'ZL25-01', 20, 5),
            ('吸嘴类', '大吸嘴', 'XZ-08A', 30, 10),
            ('轴承类', '深沟球轴承', '6205-2RS', 40, 10),
            ('切刀类', '下切刀', 'ZL25-02', 15, 5),
            ('吸嘴类', '小吸嘴', 'XZ-05B', 25, 8),
        ]
    )

    # 10 requisitions spanning 2 days
    database.executemany(
        '''INSERT INTO requisitions
           (employee_id, spare_part_id, quantity, photo_path, class_name, shift_name, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)''',
        [
            # 2026-03-28 (6 records)
            (1, 1, 2, 'photos/sample1.jpg', '甲班', '早班', '2026-03-28 08:15:00'),
            (2, 2, 1, 'photos/sample2.jpg', '乙班', '中班', '2026-03-28 10:30:00'),
            (3, 3, 3, 'photos/sample3.jpg', '丙班', '零点班', '2026-03-28 14:00:00'),
            (1, 4, 1, 'photos/sample4.jpg', '甲班', '早班', '2026-03-28 16:45:00'),
            (2, 5, 2, 'photos/sample5.jpg', '乙班', '中班', '2026-03-28 22:10:00'),
            (3, 1, 1, 'photos/sample6.jpg', '丙班', '零点班', '2026-03-28 23:55:00'),
            # 2026-03-29 (4 records)
            (1, 2, 1, 'photos/sample7.jpg', '甲班', '早班', '2026-03-29 08:00:00'),
            (2, 3, 2, 'photos/sample8.jpg', '乙班', '中班', '2026-03-29 13:20:00'),
            (3, 4, 1, 'photos/sample9.jpg', '丙班', '零点班', '2026-03-29 18:30:00'),
            (1, 5, 3, 'photos/sample10.jpg', '甲班', '早班', '2026-03-29 20:00:00'),
        ]
    )
    database.commit()
    yield database
    ctx.pop()

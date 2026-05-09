"""Seed data script for the employees table.

Idempotent: uses INSERT OR IGNORE so running multiple times
produces the same result.
"""
import os
import sqlite3


def seed_employees(db_path=None):
    """Insert sample employee records into the database.

    Args:
        db_path: Path to the SQLite database file. If None, uses
                 the default instance/app.db path.
    """
    if db_path is None:
        db_path = os.path.join(os.path.dirname(__file__), 'instance', 'app.db')

    # Ensure instance directory exists
    instance_dir = os.path.dirname(db_path)
    if instance_dir:
        os.makedirs(instance_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'operator',
            created_at TIMESTAMP DEFAULT (datetime('now','localtime'))
        );
    ''')

    conn.executemany(
        'INSERT OR IGNORE INTO employees (employee_id, name, role) VALUES (?, ?, ?)',
        [
            ('10001', '张三', 'admin'),
            ('10002', '李四', 'operator'),
            ('10003', '王五', 'operator'),
            ('10004', '赵六', 'operator'),
            ('10005', '钱七', 'operator'),
            ('10006', '孙八', 'operator'),
            ('10007', '周九', 'operator'),
            ('10008', '吴十', 'operator'),
            ('10009', '郑冬', 'operator'),
            ('10010', '陈明', 'operator'),
        ]
    )
    conn.commit()

    count = conn.execute('SELECT COUNT(*) FROM employees').fetchone()[0]
    conn.close()

    print(f'Seed data inserted. {count} employees.')


def seed_spare_parts(db_path=None):
    """Insert spare part models into the database.

    3 models for each of 5 detection categories (15 total).

    Args:
        db_path: Path to the SQLite database file. If None, uses
                 the default instance/app.db path.
    """
    if db_path is None:
        db_path = os.path.join(os.path.dirname(__file__), 'instance', 'app.db')

    # Ensure instance directory exists
    instance_dir = os.path.dirname(db_path)
    if instance_dir:
        os.makedirs(instance_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute('''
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

    conn.executemany(
        'INSERT OR IGNORE INTO spare_parts (category, model_name, spec, stock_qty, safety_stock) VALUES (?, ?, ?, ?, ?)',
        [
            # 切刀类 (3 models)
            ('切刀类', '上切刀', 'ZL25-01', 20, 5),
            ('切刀类', '下切刀', 'ZL25-02', 15, 5),
            ('切刀类', '分切刀', 'ZL25-03', 10, 3),
            # 吸嘴类 (3 models)
            ('吸嘴类', '大吸嘴', 'XZ-08A', 30, 10),
            ('吸嘴类', '小吸嘴', 'XZ-05B', 25, 8),
            ('吸嘴类', '特殊吸嘴', 'XZ-10C', 12, 4),
            # 轴承类 (3 models)
            ('轴承类', '深沟球轴承', '6205-2RS', 40, 10),
            ('轴承类', '圆锥滚子轴承', '30206', 20, 5),
            ('轴承类', '调心球轴承', '1205', 15, 5),
            # 皮带类 (3 models)
            ('皮带类', '平皮带', 'PD-800', 10, 3),
            ('皮带类', '三角带', 'A-68', 20, 5),
            ('皮带类', '同步带', 'HTD-5M-450', 8, 3),
            # 传感器类 (3 models)
            ('传感器类', '光电传感器', 'E3Z-D62', 15, 5),
            ('传感器类', '接近传感器', 'LJ12A3-4-Z/BX', 20, 5),
            ('传感器类', '温度传感器', 'PT100', 10, 3),
        ]
    )
    conn.commit()

    count = conn.execute('SELECT COUNT(*) FROM spare_parts').fetchone()[0]
    conn.close()

    print(f'Seed data inserted. {count} spare parts.')


def seed_yolo_class_mappings(db_path=None):
    """Seed YOLO class mappings from config.json detection.classes.

    Reads class definitions from config.json if available.
    Does NOT insert any hardcoded defaults - mappings should come from
    the actual YOLO model upload flow (ModelUploadView smart mapping).

    Uses INSERT OR IGNORE for idempotent re-runs.

    Args:
        db_path: Path to the SQLite database file. If None, uses
                 the default instance/app.db path.
    """
    import json

    if db_path is None:
        db_path = os.path.join(os.path.dirname(__file__), 'instance', 'app.db')

    # Ensure instance directory exists
    instance_dir = os.path.dirname(db_path)
    if instance_dir:
        os.makedirs(instance_dir, exist_ok=True)

    # Load classes from config.json only (no hardcoded fallback)
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        classes = data.get('detection', {}).get('classes', {})
    except Exception:
        classes = {}

    if not classes:
        print('No YOLO class mappings in config.json, skipping seed.')
        return

    conn = sqlite3.connect(db_path)
    # Ensure table exists
    conn.execute('''
        CREATE TABLE IF NOT EXISTS yolo_class_mappings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            yolo_class_id INTEGER NOT NULL UNIQUE,
            category_name TEXT NOT NULL
        );
    ''')

    for yolo_id_str, category_name in classes.items():
        conn.execute(
            'INSERT OR IGNORE INTO yolo_class_mappings (yolo_class_id, category_name) VALUES (?, ?)',
            (int(yolo_id_str), category_name)
        )
    conn.commit()

    count = conn.execute('SELECT COUNT(*) FROM yolo_class_mappings').fetchone()[0]
    conn.close()

    print(f'Seed data inserted. {count} YOLO class mappings.')


def seed_requisitions(db_path=None):
    """Insert sample requisition records for visual testing.

    Creates 25 requisition records spanning 4 days (2026-03-27 through
    2026-03-30) with varied employees, spare parts, and shifts.
    Idempotent: only inserts if the requisitions table is empty.

    Args:
        db_path: Path to the SQLite database file. If None, uses
                 the default instance/app.db path.
    """
    if db_path is None:
        db_path = os.path.join(os.path.dirname(__file__), 'instance', 'app.db')

    # Ensure instance directory exists
    instance_dir = os.path.dirname(db_path)
    if instance_dir:
        os.makedirs(instance_dir, exist_ok=True)

    # Ensure parent tables exist and have data
    conn = sqlite3.connect(db_path)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'operator',
            created_at TIMESTAMP DEFAULT (datetime('now','localtime'))
        );
    ''')
    conn.execute('''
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
    conn.execute('''
        CREATE TABLE IF NOT EXISTS requisitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            spare_part_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            photo_path TEXT NOT NULL,
            class_name TEXT NOT NULL,
            shift_name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (employee_id) REFERENCES employees(id),
            FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id)
        );
    ''')
    conn.commit()

    # Ensure parent records exist
    seed_employees(db_path)
    seed_spare_parts(db_path)

    # Only insert if requisitions table is empty
    count = conn.execute('SELECT COUNT(*) FROM requisitions').fetchone()[0]
    if count == 0:
        conn.executemany(
            '''INSERT INTO requisitions
               (employee_id, spare_part_id, quantity, photo_path, class_name, shift_name, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            [
                # 2026-03-27 (7 records)
                (1, 1, 2, 'photos/sample1.jpg', '甲班', '早班', '2026-03-27 08:15:00'),
                (2, 5, 1, 'photos/sample2.jpg', '乙班', '中班', '2026-03-27 10:30:00'),
                (3, 3, 3, 'photos/sample3.jpg', '丙班', '零点班', '2026-03-27 14:00:00'),
                (1, 2, 1, 'photos/sample4.jpg', '甲班', '早班', '2026-03-27 16:45:00'),
                (4, 8, 2, 'photos/sample5.jpg', '乙班', '中班', '2026-03-27 22:10:00'),
                (5, 11, 1, 'photos/sample6.jpg', '丙班', '零点班', '2026-03-27 23:55:00'),
                (6, 14, 1, 'photos/sample7.jpg', '甲班', '早班', '2026-03-27 07:30:00'),
                # 2026-03-28 (7 records)
                (7, 4, 2, 'photos/sample8.jpg', '乙班', '中班', '2026-03-28 08:15:00'),
                (8, 7, 1, 'photos/sample9.jpg', '丙班', '零点班', '2026-03-28 10:30:00'),
                (9, 10, 3, 'photos/sample10.jpg', '甲班', '早班', '2026-03-28 14:00:00'),
                (10, 13, 1, 'photos/sample11.jpg', '乙班', '中班', '2026-03-28 16:45:00'),
                (1, 6, 2, 'photos/sample12.jpg', '甲班', '早班', '2026-03-28 18:20:00'),
                (2, 9, 1, 'photos/sample13.jpg', '乙班', '中班', '2026-03-28 20:00:00'),
                (3, 12, 1, 'photos/sample14.jpg', '丙班', '零点班', '2026-03-28 22:30:00'),
                # 2026-03-29 (7 records)
                (4, 1, 1, 'photos/sample15.jpg', '甲班', '早班', '2026-03-29 08:00:00'),
                (5, 5, 2, 'photos/sample16.jpg', '乙班', '中班', '2026-03-29 10:15:00'),
                (6, 3, 1, 'photos/sample17.jpg', '丙班', '零点班', '2026-03-29 13:30:00'),
                (7, 8, 3, 'photos/sample18.jpg', '甲班', '早班', '2026-03-29 15:45:00'),
                (8, 11, 1, 'photos/sample19.jpg', '乙班', '中班', '2026-03-29 17:00:00'),
                (9, 14, 2, 'photos/sample20.jpg', '丙班', '零点班', '2026-03-29 19:20:00'),
                (10, 2, 1, 'photos/sample21.jpg', '甲班', '早班', '2026-03-29 21:00:00'),
                # 2026-03-30 (4 records)
                (1, 7, 2, 'photos/sample22.jpg', '乙班', '中班', '2026-03-30 08:00:00'),
                (2, 10, 1, 'photos/sample23.jpg', '丙班', '零点班', '2026-03-30 10:30:00'),
                (3, 13, 3, 'photos/sample24.jpg', '甲班', '早班', '2026-03-30 13:00:00'),
                (4, 4, 1, 'photos/sample25.jpg', '乙班', '中班', '2026-03-30 15:00:00'),
            ]
        )
        conn.commit()

    count = conn.execute('SELECT COUNT(*) FROM requisitions').fetchone()[0]
    conn.close()

    print(f'Seed data inserted. {count} requisitions.')


if __name__ == '__main__':
    seed_employees()
    seed_spare_parts()
    seed_requisitions()

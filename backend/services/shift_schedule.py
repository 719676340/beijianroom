"""Shift scheduling algorithm for three-shift rotation.

Implements the 三班三倒 (three-class three-shift) rotation pattern:
- Three classes: 甲班, 乙班, 丙班
- Three shifts: 早班, 中班, 零点班
- Weekly rotation per D-03

Decisions referenced:
- D-01: 三班三倒模式
- D-02: 班次时间 — 早班 08:00-16:30, 中班 16:30-01:00, 零点班 01:00-08:00
- D-03: 轮换方式 — 每周轮换一次
"""
from datetime import datetime, timedelta

# D-02: Shift time boundaries
# Each tuple: (shift_name, start_hour, start_minute, end_hour, end_minute)
SHIFTS = [
    ('早班', 8, 0, 16, 30),    # 08:00-16:30
    ('中班', 16, 30, 1, 0),     # 16:30-01:00 (next day)
    ('零点班', 1, 0, 8, 0),     # 01:00-08:00
]

CLASSES = ['甲班', '乙班', '丙班']

# Reference start date for rotation calculation.
# 2026-03-23 is a Monday. Week 0: 甲=早, 乙=中, 丙=零点.
# Claude's discretion per CONTEXT.md D-03.
REFERENCE_START_DATE = datetime(2026, 3, 23)


def get_shift_info(dt=None):
    """Return (class_name, shift_name) for the given datetime.

    Args:
        dt: datetime object. If None, uses datetime.now().

    Returns:
        Tuple of (class_name, shift_name), e.g. ('甲班', '早班').

    Algorithm:
    1. Determine shift_index from the current time of day.
    2. For midnight shift (00:00-08:00), use the previous calendar day
       as the "working date" (Pitfall 1 from RESEARCH.md).
    3. Calculate week number since REFERENCE_START_DATE.
    4. Apply rotation: class_index = (shift_index - rotation_offset) % 3.
    """
    if dt is None:
        dt = datetime.now()

    # Step 1: Determine which shift based on current time
    current_minutes = dt.hour * 60 + dt.minute

    if 8 * 60 <= current_minutes < 16 * 60 + 30:
        shift_index = 0  # 早班
    elif 16 * 60 + 30 <= current_minutes:
        shift_index = 1  # 中班
    else:
        shift_index = 2  # 零点班 (covers 00:00-08:00)

    shift_name = SHIFTS[shift_index][0]

    # Step 2: Handle midnight boundary (Pitfall 1)
    # 零点班 spans 01:00-08:00, but the shift "belongs" to the previous day.
    # Also 00:00-00:59 is still the tail end of the previous day's 零点班.
    # So if current time is before 08:00, the working date is yesterday.
    if current_minutes < 8 * 60:
        working_date = dt.date() - timedelta(days=1)
    else:
        working_date = dt.date()

    # Step 3: Calculate rotation week
    days_since_reference = (working_date - REFERENCE_START_DATE.date()).days
    week_number = days_since_reference // 7
    rotation_offset = week_number % 3

    # Step 4: Determine class from rotation
    # Week 0: 甲=早(0), 乙=中(1), 丙=零点(2)
    # Week 1: everything shifts forward by 1
    class_index = (shift_index - rotation_offset) % 3
    class_name = CLASSES[class_index]

    return class_name, shift_name

from datetime import datetime, timedelta

import pytest

from services.shift_schedule import get_shift_info


REFERENCE_START = datetime(2026, 3, 23)  # Monday - Week 0 reference


class TestShiftIdentification:
    """Tests for shift name identification based on time of day."""

    def test_morning_shift(self):
        """Monday 2026-03-23 10:00 -> 早班"""
        dt = datetime(2026, 3, 23, 10, 0)
        class_name, shift_name = get_shift_info(dt)
        assert shift_name == '早班'

    def test_afternoon_shift(self):
        """Monday 2026-03-23 20:00 -> 中班"""
        dt = datetime(2026, 3, 23, 20, 0)
        class_name, shift_name = get_shift_info(dt)
        assert shift_name == '中班'

    def test_night_shift_crosses_midnight(self):
        """Tuesday 2026-03-24 03:00 -> 零点班, uses Monday's date for rotation"""
        dt = datetime(2026, 3, 24, 3, 0)
        class_name, shift_name = get_shift_info(dt)
        assert shift_name == '零点班'


class TestShiftBoundaryEdges:
    """Tests for exact shift boundary times."""

    def test_early_shift_start_at_0800(self):
        """08:00 exactly -> 早班 starts"""
        dt = datetime(2026, 3, 23, 8, 0)
        class_name, shift_name = get_shift_info(dt)
        assert shift_name == '早班'

    def test_afternoon_shift_start_at_1630(self):
        """16:30 exactly -> 中班 starts"""
        dt = datetime(2026, 3, 23, 16, 30)
        class_name, shift_name = get_shift_info(dt)
        assert shift_name == '中班'

    def test_night_shift_start_at_0100(self):
        """01:00 exactly -> 零点班 starts"""
        dt = datetime(2026, 3, 24, 1, 0)
        class_name, shift_name = get_shift_info(dt)
        assert shift_name == '零点班'

    def test_before_midnight_still_night_shift(self):
        """00:30 (after midnight, before 01:00) -> still 零点班 from previous day's working date"""
        dt = datetime(2026, 3, 24, 0, 30)
        class_name, shift_name = get_shift_info(dt)
        assert shift_name == '零点班'


class TestWeeklyRotation:
    """Tests for weekly class rotation (甲/乙/丙 cycling)."""

    def test_week_0_morning_class_assignment(self):
        """Week 0 (2026-03-23) Monday morning -> 甲班"""
        dt = datetime(2026, 3, 23, 10, 0)  # Monday 10:00
        class_name, shift_name = get_shift_info(dt)
        assert class_name == '甲班'
        assert shift_name == '早班'

    def test_week_0_afternoon_class_assignment(self):
        """Week 0 (2026-03-23) Monday afternoon -> 乙班"""
        dt = datetime(2026, 3, 23, 18, 0)  # Monday 18:00
        class_name, shift_name = get_shift_info(dt)
        assert class_name == '乙班'
        assert shift_name == '中班'

    def test_week_0_night_class_assignment(self):
        """Week 0 (2026-03-23) Monday night -> 丙班"""
        dt = datetime(2026, 3, 24, 3, 0)  # Tuesday 03:00 (still Monday's night shift)
        class_name, shift_name = get_shift_info(dt)
        assert class_name == '丙班'
        assert shift_name == '零点班'

    def test_week_1_morning_shift_rotates(self):
        """Week 1 (2026-03-30) -> class assignments shift"""
        dt = datetime(2026, 3, 30, 10, 0)  # Monday 10:00
        class_name, shift_name = get_shift_info(dt)
        # Week 1: rotation_offset=1, so shift 0 (早班) maps to class (0-1)%3 = 2 -> 丙班
        assert class_name == '丙班'
        assert shift_name == '早班'

    def test_week_2_morning_shift_rotates_again(self):
        """Week 2 (2026-04-06) -> third permutation"""
        dt = datetime(2026, 4, 6, 10, 0)  # Monday 10:00
        class_name, shift_name = get_shift_info(dt)
        # Week 2: rotation_offset=2, so shift 0 (早班) maps to class (0-2)%3 = 1 -> 乙班
        assert class_name == '乙班'
        assert shift_name == '早班'

    def test_week_3_cycles_back_to_week_0(self):
        """Week 3 (2026-04-13) -> same assignment as week 0"""
        dt = datetime(2026, 4, 13, 10, 0)  # Monday 10:00
        class_name, shift_name = get_shift_info(dt)
        # Week 3: rotation_offset=0, so shift 0 (早班) maps to class (0-0)%3 = 0 -> 甲班
        assert class_name == '甲班'
        assert shift_name == '早班'


class TestMidnightBoundary:
    """Tests for the midnight shift date boundary handling (Pitfall 1)."""

    def test_midnight_uses_previous_day_for_rotation(self):
        """零点班 (01:00-08:00) should use previous day for rotation calculation.

        If it's Tuesday 03:00, the working date should be Monday.
        This ensures rotation week is calculated correctly.
        """
        # Monday 2026-03-23 at 20:00 is 中班 with 乙班
        monday_afternoon = datetime(2026, 3, 23, 20, 0)
        _, monday_shift = get_shift_info(monday_afternoon)
        assert monday_shift == '中班'

        # Tuesday 2026-03-24 at 03:00 is 零点班 - should use Monday's date for rotation
        tuesday_night = datetime(2026, 3, 24, 3, 0)
        class_name, shift_name = get_shift_info(tuesday_night)
        assert shift_name == '零点班'
        # Working date is Monday (week 0), night shift (shift_index=2)
        # class_index = (2 - 0) % 3 = 2 -> 丙班
        assert class_name == '丙班'

    def test_early_morning_before_1am(self):
        """00:00-00:59 should also use previous day for rotation.

        A Tuesday at 00:30 is still the 零点班 that started on Monday.
        """
        tuesday_0030 = datetime(2026, 3, 24, 0, 30)
        class_name, shift_name = get_shift_info(tuesday_0030)
        assert shift_name == '零点班'
        # Working date should be Monday (week 0), night shift (shift_index=2)
        # class_index = (2 - 0) % 3 = 2 -> 丙班
        assert class_name == '丙班'

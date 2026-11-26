"""Unit tests for models and date helper utilities."""

import unittest
from datetime import date

from flowhcm.models import (
    DayAttendanceStatus,
    generate_month_dates,
    generate_range_dates,
    parse_date,
    parse_int_ranges,
    parse_weekdays,
)


class TestModels(unittest.TestCase):

    def test_parse_date_various_formats(self):
        expected = date(2026, 11, 25)
        self.assertEqual(parse_date("2026-11-25"), expected)
        self.assertEqual(parse_date("25/11/2026"), expected)
        self.assertEqual(parse_date("25/Nov/2026"), expected)
        self.assertEqual(parse_date("25-Nov-2026"), expected)
        self.assertEqual(parse_date("25-November-2026"), expected)
        self.assertEqual(parse_date("25-Nov-26 (Wednesday)"), expected)

    def test_parse_int_ranges(self):
        self.assertEqual(parse_int_ranges("1-4,7,10-12"), [1, 2, 3, 4, 7, 10, 11, 12])
        self.assertEqual(parse_int_ranges("5"), [5])
        self.assertEqual(parse_int_ranges("10-8"), [8, 9, 10])  # reversed range
        self.assertEqual(parse_int_ranges(""), [])

    def test_parse_weekdays(self):
        # Monday is 0, Sunday is 6
        self.assertEqual(parse_weekdays("mon-fri"), {0, 1, 2, 3, 4})
        self.assertEqual(parse_weekdays("mon,wed,fri"), {0, 2, 4})
        self.assertEqual(parse_weekdays("sat-sun"), {5, 6})
        self.assertEqual(parse_weekdays(""), set(range(7)))

    def test_generate_month_dates_weekdays_filter(self):
        # November 2026 has 30 days. Nov 1 is Sunday (weekday 6).
        # Mon-Fri should exclude Nov 1, 7, 8, 14, 15, 21, 22, 28, 29 (9 weekend days -> 21 weekdays)
        weekdays_only = {0, 1, 2, 3, 4}
        dates = generate_month_dates(2026, 11, weekdays=weekdays_only)
        self.assertEqual(len(dates), 21)
        for d in dates:
            self.assertIn(d.weekday(), weekdays_only)

    def test_generate_range_dates(self):
        start = date(2026, 11, 1)
        end = date(2026, 11, 5)
        dates = generate_range_dates(start, end)
        self.assertEqual(len(dates), 5)
        self.assertEqual(dates[0], start)
        self.assertEqual(dates[-1], end)

    def test_day_attendance_status_properties(self):
        day_absent = DayAttendanceStatus(
            date_val=date(2026, 11, 2),
            day_str="02-Nov",
            weekday_str="Mon",
            flag_name="Absent",
            flag_category_id=4,
        )
        self.assertTrue(day_absent.is_absent)
        self.assertFalse(day_absent.is_present)

        day_present = DayAttendanceStatus(
            date_val=date(2026, 11, 3),
            day_str="03-Nov",
            weekday_str="Tue",
            flag_name="Present",
            flag_category_id=0,
        )
        self.assertTrue(day_present.is_present)
        self.assertFalse(day_absent.is_present)


if __name__ == "__main__":
    unittest.main()

"""Unit tests for formatters and badges."""

import unittest

from flowhcm.formatters import badge_for_flag, badge_for_status, format_table


class TestFormatters(unittest.TestCase):

    def test_badges(self):
        b_present = badge_for_flag("Present")
        self.assertIn("Present", b_present)

        b_absent = badge_for_flag("Absent")
        self.assertIn("Absent", b_absent)

        b_approved = badge_for_status("Approved")
        self.assertIn("Approved", b_approved)

        b_pending = badge_for_status("Pending")
        self.assertIn("Pending", b_pending)

    def test_format_table(self):
        headers = ["Name", "Score", "City"]
        rows = [
            ["Alice", 95, "Karachi"],
            ["Bob", 88, "Lahore"],
        ]
        table = format_table(headers, rows, aligns=["left", "right", "left"])
        lines = table.splitlines()
        self.assertEqual(len(lines), 4)  # header, separator, 2 rows
        self.assertIn("Alice", lines[2])
        self.assertIn("Karachi", lines[2])
        self.assertIn("Bob", lines[3])


if __name__ == "__main__":
    unittest.main()

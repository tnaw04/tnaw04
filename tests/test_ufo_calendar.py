from datetime import date, timedelta
import unittest

from tools.ufo.calendar_source import parse_calendar


def document(days=365, total=2, missing=False):
    start = date(2025, 11, 30)
    cells = []
    for i in range(days):
        level = 2 if i == 3 else 0
        count = "2 contributions" if level else "No contributions"
        end = (
            ""
            if missing and i == 7
            else f'<tool-tip for="day-{i}">{count} on a date.</tool-tip>'
        )
        cells.append(
            f'<td data-level="{level}" id="day-{i}" data-date="{start+timedelta(days=i)}"></td>{end}'
        )
    return f"<h2>{total} contributions in the last year</h2>" + "".join(cells)


class CalendarTests(unittest.TestCase):
    def test_summary_and_all_daily_levels(self):
        snapshot = parse_calendar(document())
        self.assertEqual(snapshot.total, 2)
        self.assertEqual(len(snapshot.days), 365)
        self.assertEqual(snapshot.days[3], (date(2025, 12, 3), 2))
        self.assertEqual(snapshot.days[-1][0], date(2026, 11, 29))

    def test_reject_missing_tooltip(self):
        with self.assertRaisesRegex(ValueError, "daily"):
            parse_calendar(document(missing=True))

    def test_keep_githubs_displayed_total_when_grid_differs(self):
        snapshot = parse_calendar(document(total=5))
        self.assertEqual(snapshot.total, 5)
        self.assertEqual(snapshot.daily_total, 2)

    def test_reject_missing_summary(self):
        with self.assertRaisesRegex(ValueError, "total"):
            parse_calendar(document().replace("in the last year", "elsewhere"))

    def test_reject_partial_calendar(self):
        with self.assertRaisesRegex(ValueError, "calendar"):
            parse_calendar(document(days=30))

    def test_reject_impossible_level(self):
        with self.assertRaisesRegex(ValueError, "level"):
            parse_calendar(document().replace('data-level="2"', 'data-level="9"'))


if __name__ == "__main__":
    unittest.main()

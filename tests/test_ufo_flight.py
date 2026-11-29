import unittest

from tools.ufo.render_rounds import dialogue_rounds
from tools.ufo.render_ufo import column_collected, flight


class FlightTests(unittest.TestCase):
    def test_pickup_stays_empty_for_a_full_flight(self):
        poses = flight(16, {0, 4, 15})
        for column in (0, 4, 15):
            current = [pose for pose in poses if pose.week == column]
            self.assertFalse(column_collected(current[0], column))
            self.assertTrue(
                all(not column_collected(pose, column) for pose in current if pose.beam)
            )
            self.assertTrue(column_collected(current[-1], column))
            self.assertTrue(
                all(
                    column_collected(pose, column)
                    for pose in poses
                    if pose.week > column
                )
            )
        self.assertEqual(poses[0].size, 45)
        self.assertEqual(poses[-1].size, 110)

    def test_dense_calendar_has_no_dialogue_poses(self):
        poses = flight(53, set(range(53)))
        self.assertFalse(any(pose.dialogue for pose in poses))

    def test_rounds_have_four_distinct_sets(self):
        self.assertEqual(len(set(dialogue_rounds(428))), 4)


if __name__ == "__main__":
    unittest.main()

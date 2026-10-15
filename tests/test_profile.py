import datetime as dt
import json
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from gitlab_data import daily, pages, streaks, visible
from profile_svg import activity_card, grid, language_card, snake_card, snake_route, streak_card


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.today = dt.date(2026, 10, 15)
        self.zone = ZoneInfo("Europe/Sofia")
        self.counts = daily([], "ltseverydayyou", self.today, self.zone)

    def event(self, eid, stamp, author="ltseverydayyou"):
        return {"id": eid, "created_at": stamp, "author_username": author}

    def test_activity_filters_author_and_deduplicates_events(self):
        event = self.event(1, "2026-10-14T12:00:00Z")
        rows = [event, event, self.event(2, "2026-10-14T12:00:00Z", "someone-else")]
        result = daily(rows, "ltseverydayyou", self.today, self.zone)
        self.assertEqual(result["2026-10-14"], 1)
        self.assertEqual(sum(result.values()), 1)

    def test_activity_uses_local_dates_and_bounds_the_calendar(self):
        rows = [self.event(1, "2026-10-14T22:00:00Z"), self.event(2, "2024-01-01T12:00:00Z"), self.event(3, "2026-10-16T12:00:00Z")]
        result = daily(rows, "ltseverydayyou", self.today, self.zone)
        self.assertEqual(result["2026-10-15"], 1)
        self.assertEqual(sum(result.values()), 1)
        self.assertEqual(len(result), 365)

    def test_streak_remains_current_until_today_is_over(self):
        for day in (12, 13, 14):
            self.counts[f"2026-10-{day}"] = 1
        self.assertEqual(streaks(self.counts, self.today), (3, 3))
        self.counts["2026-10-15"] = 2
        self.assertEqual(streaks(self.counts, self.today), (4, 4))

    def test_longest_streak_survives_a_break(self):
        for day in (1, 2, 3, 4, 14, 15):
            self.counts[f"2026-10-{day:02}"] = 1
        self.assertEqual(streaks(self.counts, self.today), (2, 4))
        self.assertEqual(streaks({}, self.today), (0, 0))

    def test_only_public_projects_in_exact_namespace_are_counted(self):
        own = {"visibility": "public", "namespace": {"full_path": "ltseverydayyou"}}
        self.assertTrue(visible(own, "ltseverydayyou"))
        self.assertFalse(visible({**own, "visibility": "private"}, "ltseverydayyou"))
        self.assertFalse(visible({**own, "namespace": {"full_path": "ltseverydayyou-extra"}}, "ltseverydayyou"))

    def test_pagination_reads_every_page(self):
        with patch("gitlab_data.request", side_effect=[([1, 2], {"X-Next-Page": "2"}), ([3], {})]) as req:
            self.assertEqual(list(pages("/events")), [1, 2, 3])
            self.assertEqual(req.call_args.args[1]["page"], 2)

    def test_repeated_pagination_cursor_fails_instead_of_looping(self):
        with patch("gitlab_data.request", return_value=([1], {"X-Next-Page": "2"})):
            with self.assertRaises(ValueError):
                list(pages("/events"))

    def test_snake_covers_each_cell_without_teleporting(self):
        for cols in (1, 2, 52, 53, 54):
            route = snake_route(cols)
            self.assertEqual(route[0], route[-1])
            for a, b in zip(route, route[1:]):
                self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1)
            inside = [(x, y) for x, y in route if 0 <= x < cols and 0 <= y < 7]
            self.assertEqual(len(inside), cols * 7)
            self.assertEqual(len(set(inside)), cols * 7)

    def test_cards_are_valid_self_contained_svg(self):
        data = {
            "username": "test<&>", "timezone": "Europe/Sofia", "date": str(self.today),
            "daily": self.counts, "events": 0, "current_streak": 0, "longest_streak": 0,
            "projects": 19, "stars": 2, "forks": 3, "active_days": 0, "languages": {},
        }
        for render in (streak_card, language_card, activity_card, snake_card):
            markup = render(data)
            root = ET.fromstring(markup)
            self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
            self.assertNotIn("<script", markup)
            self.assertNotIn("github", markup.casefold())
        data["daily"][str(self.today)] = 9
        data["languages"] = {"Lua&Luau": 2, "Python": 1}
        self.assertIn("Lua&amp;Luau", language_card(data))
        self.assertIn("prefers-reduced-motion", snake_card(data))
        self.assertIn("@keyframes eat", snake_card(data))
        ET.fromstring(snake_card(data))

    def test_grid_keeps_dates_in_chronological_week_columns(self):
        data = {"daily": self.counts}
        cols, cells = grid(data)
        valid = [day for _, _, day, _, _, active in cells if active]
        self.assertEqual(valid, sorted(self.counts))
        self.assertIn(cols, (53, 54))

    def test_readme_uses_only_gitlab_for_generated_statistics(self):
        root = Path(__file__).resolve().parents[1]
        readme = (root / "README.md").read_text()
        stats = readme.split("## GitLab Stats")[1]
        self.assertNotIn("github", stats.casefold())
        for name in ("streak", "languages", "activity", "snake"):
            self.assertIn(f"/ltseverydayyou/{name}.svg", stats)
        config = json.loads((root / "profile.json").read_text())
        self.assertEqual(config["username"], "ltseverydayyou")


if __name__ == "__main__":
    unittest.main()

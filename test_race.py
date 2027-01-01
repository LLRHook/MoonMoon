import math
import random
import unittest

from benchmark import fly_course
from game import COURSES, HZ, ROUND_TICKS, Game, Phase, replay_flight, touches


class RaceTests(unittest.TestCase):
    def winner(self, course, draws=1):
        game = Game(course)
        game.press("space")
        game.release("space")
        fly_course(game, draws)
        self.assertEqual(game.phase, Phase.WON)
        return game

    def test_every_course_replays_at_each_tick_and_draw_rate(self):
        for name in COURSES:
            game = self.winner(name)
            code = game.export_win()
            self.assertEqual(self.winner(name, 6).export_win(), code)
            replay = replay_flight(code.replace("\n", "\r\n"))
            self.assertEqual((game.score, game.ticks), (replay.score, replay.ticks))
            self.assertEqual(len(code), len(name) + game.ticks + 6)
            for tick in range(game.ticks + 1):
                self.assertEqual(game.best_run.at(tick), replay.best_run.at(tick))

    def test_imported_rival_never_sets_personal_best(self):
        rival = self.winner("sling")
        game = Game("sling")
        game.rival = rival.best_run
        game.press("g")
        game.press("space")
        game.advance(1_000_000_000 // HZ + 1)
        self.assertEqual(game.ghost_pose, rival.best_run.at(1))
        self.assertEqual(game.best, 0)
        with self.assertRaises(ValueError):
            game.export_win()
        game.press("r")
        fly_course(game)
        self.assertEqual(game.export_win(), rival.export_win())
        self.assertIsNot(game.best_run, game.rival)

    def test_invalid_or_extra_inputs_cannot_supply_a_win(self):
        good = self.winner("twin").export_win().rstrip()
        for code in ("MM2:twin:4", "MM1:twin:", "MM1:sling:5", "MM1:other:4", "MM1:twin:9",
                     "MM1:twin:4:700", "MM1:twin:" + "4" * (ROUND_TICKS + 1),
                     "MM1:twin:" + "4" * ROUND_TICKS, good[:-1], good + "0"):
            with self.assertRaises(ValueError, msg=code[:20]):
                replay_flight(code)

    def test_box_skip_preserves_swept_discs(self):
        rng = random.Random(5168)
        for _ in range(10000):
            a, b, c, d = [(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(4)]
            radius = rng.randint(0, 30)
            x, y = a[0] - c[0], a[1] - c[1]
            dx, dy = b[0] - d[0] - x, b[1] - d[1] - y
            length = dx * dx + dy * dy
            t = min(1, max(0, -(x * dx + y * dy) / length)) if length else 0
            self.assertEqual(touches(a, b, c, d, radius), math.hypot(x + t * dx, y + t * dy) <= radius)

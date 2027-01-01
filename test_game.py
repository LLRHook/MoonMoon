"""Deterministic simulation, view and timer checks without a Tk interpreter."""

import math
import unittest

from benchmark import CountingCanvas, fly_course
from game import (BOTTOM, HZ, LEFT, MAX_FRAME_NS, RIGHT, ROUND_TICKS, ROUTE,
                  SECOND, SHIELD_TICKS, SPAWN, SPEED, TOP, Game, Phase, Replay,
                  moon_positions, touches)
from main import Flight, MILLISECOND
from view import HEADINGS, Scene, triangle


def launch():
    game = Game()
    game.press("space")
    game.release("space")
    return game


def run_second(game, fps):
    for i in range(fps):
        game.advance((i + 1) * SECOND // fps - i * SECOND // fps)


class RulesTests(unittest.TestCase):
    def test_ready_pause_repeat_and_focus_loss(self):
        game = Game()
        game.advance(SECOND)
        self.assertEqual((game.phase, game.ticks), (Phase.READY, 0))
        game.press("space")
        game.press("p")
        game.press("p")
        game.advance(SECOND)
        self.assertEqual((game.phase, game.ticks), (Phase.PAUSED, 0))
        game.release("p")
        game.press("p")
        game.press("w")
        game.blur()
        self.assertEqual(game.phase, Phase.PAUSED)
        self.assertFalse(game.held)
        game.press("space")
        run_second(game, 60)
        self.assertEqual((game.position, game.ticks), (SPAWN, HZ))

    def test_fixed_steps_ignore_render_rate_and_key_repeat(self):
        results = []
        for fps in (10, 30, 60, 144):
            game = launch()
            for _ in range(fps):
                game.press("right")
            run_second(game, fps)
            self.assertAlmostEqual(game.position[0], SPAWN[0] + SPEED)
            results.append((game.position, game.moons, game.ticks, game.remainder))
        self.assertEqual(len(set(results)), 1)

    def test_aliases_opposites_and_diagonal_speed(self):
        game = launch()
        for key in ("d", "right", "a"):
            game.press(key)
        game.advance(MAX_FRAME_NS)
        self.assertEqual(game.position, SPAWN)
        game.release("a")
        game.release("right")
        game.press("down")
        game.advance(MAX_FRAME_NS)
        self.assertAlmostEqual(math.dist(SPAWN, game.position), SPEED / 10)
        self.assertEqual(game.heading, (1, 1))

    def test_bounds_and_catch_up_limit(self):
        game = launch()
        game.press("left")
        game.press("up")
        game.advance(5 * SECOND)
        self.assertEqual(game.ticks, HZ // 10)
        run_second(game, 30)
        self.assertEqual(game.position, (LEFT + 12, TOP + 12))
        game.position = RIGHT - 13, BOTTOM - 13
        game.held.clear()
        game.press("s")
        game.press("d")
        game.advance(MAX_FRAME_NS)
        self.assertEqual(game.position, (RIGHT - 12, BOTTOM - 12))

    def test_contact_radius_and_pickup_only_once(self):
        self.assertTrue(touches((0, 0), (0, 0), (3, 4), (3, 4), 5))
        self.assertFalse(touches((0, 0), (0, 0), (3, 4.01), (3, 4.01), 5))
        game = launch()
        game.position = ROUTE[0]
        run_second(game, 10)
        self.assertEqual((game.collected, game.score), (1, 100))

    def test_moving_discs_graze_between_samples(self):
        self.assertTrue(touches((-1, 0), (1, 0), (1, 26), (-1, 26), 26))
        self.assertFalse(touches((-1, 0), (1, 0), (1, 26.1), (-1, 26.1), 26))
        self.assertFalse(touches((0, 0), (1, 0), (-2, 0), (-2, 0), 1))

    def test_collision_during_catch_up_and_invulnerability(self):
        game = launch()
        game.position = moon_positions(1)[0]
        game.advance(MAX_FRAME_NS)
        self.assertEqual((game.hull, game.shield), (2, SHIELD_TICKS - 11))
        game.position = moon_positions(13)[0]
        game.advance(MAX_FRAME_NS)
        self.assertEqual(game.hull, 2)
        game.shield = 1
        game.position = moon_positions(25)[0]
        game.advance(MAX_FRAME_NS)
        self.assertEqual(game.hull, 1)

    def test_lethal_hit_precedes_simultaneous_pickup(self):
        game = launch()
        game.ticks = 322
        game.moons = moon_positions(game.ticks)
        game.position = ROUTE[3]  # The inner moon crosses this star on tick 323.
        game.collected, game.hull = 3, 1
        game.advance(MAX_FRAME_NS)
        self.assertEqual((game.phase, game.ticks, game.score), (Phase.CRASHED, 323, 300))

    def test_timeout_freezes_and_restart_resets_progress(self):
        game = launch()
        game.ticks = ROUND_TICKS - 1
        game.moons = moon_positions(game.ticks)
        game.collected = 2
        game.advance(MAX_FRAME_NS)
        game.advance(MAX_FRAME_NS)
        self.assertEqual((game.phase, game.ticks, game.best), (Phase.TIMEOUT, ROUND_TICKS, 200))
        game.press("r")
        self.assertEqual((game.ticks, game.score, game.best, game.phase), (0, 0, 200, Phase.PLAYING))
        game.advance(MAX_FRAME_NS)
        game.press("r")
        self.assertEqual(game.ticks, HZ // 10)

    def test_last_tick_can_win(self):
        game = launch()
        game.collected = len(ROUTE) - 1
        game.position = ROUTE[-1]
        game.ticks = ROUND_TICKS - 1
        game.moons = moon_positions(game.ticks)
        game.advance(MAX_FRAME_NS)
        self.assertEqual((game.phase, game.score), (Phase.WON, 950))

    def test_route_can_be_flown_using_only_directions(self):
        game = launch()
        fly_course(game)
        self.assertEqual((game.phase, game.score, game.best), (Phase.WON, 1090, 1090))
        game.press("space")
        self.assertEqual((game.position, game.hull, game.shield, game.best), (SPAWN, 3, 0, 1090))


class ReplayTests(unittest.TestCase):
    def test_off_by_default_and_only_completed_courses_qualify(self):
        game = launch()
        self.assertFalse(game.ghost_enabled)
        game.press("g")
        game.press("g")
        self.assertTrue(game.ghost_enabled)
        run_second(game, 10)
        self.assertIsNone(game.ghost_pose)
        game.press("r")
        self.assertEqual(game.ticks, 0)
        for _ in range(30):
            run_second(game, 10)
        self.assertEqual(game.phase, Phase.TIMEOUT)
        self.assertIsNone(game.best_run)
        self.assertIsNone(game._attempt)
        game.blur()
        game.press("space")
        game.hull = 1
        game.position = game.moons[0]
        game.advance(MAX_FRAME_NS)
        self.assertEqual(game.phase, Phase.CRASHED)
        self.assertIsNone(game.best_run)
        self.assertIsNone(game._attempt)

    def test_strict_score_improvements_replace_the_previous_win(self):
        game = launch()
        fly_course(game)
        first = game.best_run
        self.assertIsNotNone(first)
        self.assertIsNone(game.ghost_pose)
        for delay in (0, 5, 15):  # Equal score, lower score, then a crash.
            game.press("r")
            for _ in range(delay):
                game.advance(MAX_FRAME_NS)
            fly_course(game)
            self.assertIs(game.best_run, first)
            self.assertIsNone(game._attempt)
        game.press("space")
        for _ in range(25):
            game.advance(MAX_FRAME_NS)
        fly_course(game)
        # A slower flight with more hull left can beat a faster one.
        self.assertEqual(game.best, 1120)
        self.assertIsNot(game.best_run, first)
        self.assertGreater(game.best_run.last_tick, first.last_tick)
        self.assertIsNone(Game().best_run)

    def test_recording_and_playback_match_at_every_tick(self):
        game = launch()
        fly_course(game)
        best = game.best_run
        self.assertEqual(best.at(0), (SPAWN, (0, -1)))
        self.assertEqual(best.at(game.ticks), (game.position, game.heading))
        self.assertIsNone(best.at(game.ticks + 1))
        game.press("g")
        game.press("space")
        # One step per draw, compared with 12 steps per draw in the first run.
        previous = 0
        for tick in range(best.last_tick + 1):
            self.assertEqual(game.ticks, tick)
            self.assertEqual(game.ghost_pose, best.at(tick))
            # The first whole nanosecond at or after the next tick boundary.
            now = ((tick + 1) * SECOND + HZ - 1) // HZ
            game.advance(now - previous)
            previous = now
        self.assertIsNone(game.ghost_pose)
        self.assertEqual((game.position, game.collected, game.hull), (SPAWN, 0, 3))
        game.press("r")
        self.assertEqual(game.ghost_pose, best.at(0))
        fly_course(game, frames_per_turn=12)
        self.assertEqual((game.phase, game.score), (Phase.WON, 1090))
        other = launch()
        fly_course(other, frames_per_turn=6)
        self.assertEqual(best.last_tick, other.best_run.last_tick)
        for tick in range(best.last_tick + 1):
            self.assertEqual(best.at(tick), other.best_run.at(tick))

    def test_pause_and_toggle_seek_by_simulated_time(self):
        game = launch()
        fly_course(game)
        game.press("space")
        run_second(game, 144)
        self.assertIsNone(game.ghost_pose)
        game.press("g")
        pose = game.best_run.at(HZ)
        self.assertEqual(game.ghost_pose, pose)
        game.blur()
        run_second(game, 30)
        self.assertEqual(game.ghost_pose, pose)
        game.press("g")
        self.assertIsNone(game.ghost_pose)
        game.release("g")
        game.press("g")
        game.press("space")
        run_second(game, 30)
        self.assertEqual(game.ghost_pose, game.best_run.at(2 * HZ))

    def test_fixed_capacity_includes_final_tick(self):
        replay = Replay()
        replay.record(ROUND_TICKS, (1.5, 2.5), (-1, 1))
        self.assertEqual(replay.at(ROUND_TICKS), ((1.5, 2.5), (-1, 1)))
        self.assertEqual(len(replay._data), 18 * (ROUND_TICKS + 1))


class ViewTests(unittest.TestCase):
    def test_absolute_heading_and_original_shape(self):
        self.assertEqual(triangle(50, 75, (0, -1)), (45, 80, 50, 70, 55, 80))
        for dx, dy in HEADINGS:
            _, _, nose_x, nose_y, _, _ = triangle(0, 0, (dx, dy))
            self.assertAlmostEqual(nose_x * dy, nose_y * dx)
            self.assertGreater(nose_x * dx + nose_y * dy, 0)

    def test_no_new_items_or_redundant_stationary_writes(self):
        canvas = CountingCanvas()
        scene = Scene(canvas)
        game = launch()
        scene.draw(game)
        before = vars(canvas).copy()
        scene.draw(game)
        self.assertEqual(vars(canvas), before)
        for _ in range(100):
            game.advance(SECOND // 50)
            scene.draw(game)
        self.assertEqual(canvas.poses, 1)
        self.assertEqual(canvas.moves - before["moves"], 200)
        game.blur()
        scene.draw(game)
        game.press("r")
        scene.draw(game)
        self.assertEqual(canvas.items, before["items"])


class Scheduler:
    def __init__(self):
        self.jobs = {}
        self.now = 0

    def after(self, delay, callback, *args):
        token = object()
        self.jobs[token] = (delay, callback, args)
        return token

    def after_idle(self, callback, *args):
        return self.after(0, callback, *args)

    def after_cancel(self, token):
        del self.jobs[token]

    def fire(self, token):
        delay, callback, args = self.jobs.pop(token)
        self.now += delay * MILLISECOND
        callback(*args)


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.root = Scheduler()
        self.flight = Flight(self.root, Scene(CountingCanvas()), lambda: self.root.now)

    def test_ghost_toggle_refreshes_even_when_not_ticking(self):
        f = self.flight
        f.press("g")
        self.assertIn("Win first", f.scene.last_status)
        self.assertFalse(self.root.jobs)
        f.press("space")
        f.press("p")
        f.release("g")
        self.root.fire(f.releases["g"])
        f.press("g")
        self.assertIn("off", f.scene.last_status)
        self.assertFalse(self.root.jobs)
        self.assertEqual(f.game.phase, Phase.PAUSED)

    def test_single_timer_deadlines_and_stopping(self):
        f = self.flight
        self.assertFalse(self.root.jobs)
        f.press("space")
        for _ in range(60):
            self.assertEqual(len(self.root.jobs), 1)
            self.root.fire(f.timer)
        self.assertEqual(self.root.now, SECOND)
        self.assertEqual(f.game.ticks, HZ)
        f.press("p")
        self.assertFalse(self.root.jobs)
        self.root.now += 10 * SECOND
        f.press("r")
        self.root.fire(f.timer)
        self.assertEqual(f.game.ticks, 2)
        f.game.ticks = ROUND_TICKS - 1
        self.root.fire(f.timer)
        self.assertFalse(self.root.jobs)

    def test_repeat_pairs_and_focus_cancel_pending_callbacks(self):
        f = self.flight
        f.press("space")
        f.press("right")
        f.release("right")
        f.press("right")
        self.assertEqual(len(self.root.jobs), 1)
        self.root.now += 50 * MILLISECOND
        f.release("right")
        self.root.fire(f.releases["right"])
        self.assertAlmostEqual(f.game.position[0], SPAWN[0] + SPEED / 20)
        f.release("space")
        f.blur()
        self.assertFalse(self.root.jobs)
        self.assertFalse(f.game.held)


if __name__ == "__main__":
    unittest.main()

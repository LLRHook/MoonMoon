"""Offline comparison of ship geometry and a bounded-work Canvas trace."""

import math
import platform
import statistics
import timeit

from game import Game, HZ, Phase, Replay, ROUND_TICKS, ROUTE, SECOND
from view import Scene, triangle


# Baseline copied from main.py at 7a13bcd, so no Git history is needed to run.
def rotate_shape(shape, angle, center):
    new_coords = []
    for i in range(0, len(shape), 2):
        x, y = shape[i], shape[i + 1]
        new_x = (x - center[0]) * math.cos(angle) - (y - center[1]) * math.sin(angle) + center[0]
        new_y = (x - center[0]) * math.sin(angle) + (y - center[1]) * math.cos(angle) + center[1]
        new_coords.extend([new_x, new_y])
    return new_coords


SHAPE = [45, 80, 50, 70, 55, 80]
CENTER = (50, 75)
POSES = ((0, (0, -1)), (math.pi / 2, (1, 0)),
         (math.pi, (0, 1)), (-math.pi / 2, (-1, 0)))


def original():
    for angle, _ in POSES:
        rotate_shape(SHAPE, angle, CENTER)


def cached():
    for _, heading in POSES:
        triangle(50.0, 75.0, heading, 1.0)


def compare():
    for angle, heading in POSES:
        before = rotate_shape(SHAPE, angle, CENTER)
        after = triangle(50.0, 75.0, heading, 1.0)
        if not all(math.isclose(a, b) for a, b in zip(before, after)):
            raise ValueError("ship geometry changed")
    times = {}
    rounds = 5000
    for fn in (original, cached):
        samples = timeit.repeat(fn, number=rounds, repeat=5)
        times[fn] = statistics.median(samples) * 1e9 / (rounds * len(POSES))
        print(f"{fn.__name__}: {times[fn]:.1f} ns/pose")
    print(f"Geometry speedup: {times[original] / times[cached]:.2f}x (median of 5 x 20,000 poses)")


class CountingCanvas:
    """Count calls at the Canvas boundary. No Tk or display required."""

    def __init__(self):
        self.items = self.moves = self.writes = self.poses = 0

    def create(self, *args, **kwargs):
        self.items += 1
        return self.items

    create_text = create_arc = create_oval = create_polygon = create_rectangle = create_line = create

    def move(self, *args):
        self.moves += 1

    def coords(self, *args):
        self.poses += 1

    def itemconfigure(self, *args, **kwargs):
        self.writes += 1


def fly_course(game, frames_per_turn=1):
    """Steer toward the target every 100 ms, independent of draw cadence."""
    fps = 10 * frames_per_turn
    for _ in range(ROUND_TICKS * 10 // HZ):
        if game.phase != Phase.PLAYING:
            break
        x, y = game.position
        tx, ty = ROUTE[game.collected]
        for key, distance in (("a", x - tx), ("d", tx - x), ("w", y - ty), ("s", ty - y)):
            if distance > 10:
                game.press(key)
            else:
                game.release(key)
        for frame in range(frames_per_turn):
            game.advance((frame + 1) * SECOND // fps - frame * SECOND // fps)
    if game.phase == Phase.PLAYING:
        raise ValueError("test pilot exceeded round duration")
    game.blur()


def trace(game):
    canvas = CountingCanvas()
    scene = Scene(canvas)
    initial = canvas.items
    game.press("r")
    scene.draw(game)
    frames = ROUND_TICKS * 60 // HZ
    previous = 0
    for frame in range(frames):
        # Follow the perimeter, including time holding against each wall.
        if frame % 180 == 0:
            game.release(("up", "right", "down", "left")[frame // 180 % 4])
            game.press(("right", "down", "left", "up")[frame // 180 % 4])
        now = (frame + 1) * SECOND // 60
        game.advance(now - previous)
        scene.draw(game)
        previous = now
    if game.phase != Phase.TIMEOUT or game.ticks != ROUND_TICKS or canvas.items != initial:
        raise ValueError("incomplete round or new Canvas items during play")
    game.blur()
    return canvas


def compare_replay():
    game = Game()
    game.press("space")
    fly_course(game)
    best = game.best_run
    if not best:
        raise ValueError("test pilot did not finish")
    print(f"Winning run: {best.last_tick} ticks. Two replay buffers hold "
          f"at most {2 * Replay.capacity:,} bytes of pose data.")
    counts = []
    for enabled in (False, True):
        if enabled:
            game.press("g")
        canvas = trace(game)
        counts.append(canvas.poses)
        samples = timeit.repeat(lambda: trace(game), number=1, repeat=5)
        print(f"Ghost {'on' if enabled else 'off'}: {statistics.median(samples)*1000:.2f} ms "
              f"per headless flight (median of 5), {canvas.poses} ship writes, "
              f"{canvas.moves} group moves, {canvas.writes} property writes")
        if game.best_run is not best or game.ghost_enabled != enabled:
            raise ValueError("perimeter trace changed best replay or toggle")
    extra = counts[1] - counts[0]
    if not 0 < extra <= 1 + (best.last_tick * 60 + HZ - 1) // HZ:
        raise ValueError("missing or excessive ghost updates")
    print(f"Launch plus {ROUND_TICKS * 60 // HZ} draws, {game.ticks} physics steps, "
          f"{canvas.items} initial items, 0 new items, {extra} extra ghost poses")


if __name__ == "__main__":
    print(platform.python_implementation(), platform.python_version(), platform.system())
    compare()
    compare_replay()

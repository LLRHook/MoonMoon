"""MoonMoon rules. Time and controls come from the caller, never from Tk."""

from enum import Enum, auto
from math import cos, hypot, sin
from struct import Struct

SIZE = 500
LEFT, TOP, RIGHT, BOTTOM = 12, 50, 488, 462
CENTER = (250, 256)
SPAWN = (50, 75)
# Each star lights the next. The same route makes scores comparable.
ROUTE = (
    (153, 118), (406, 240), (126, 377), (249, 166),
    (393, 381), (87, 251), (338, 111), (250, 344),
)
COURSES = {
    "twin": ("Twin Orbits", ROUTE),
    "sling": ("Slingshot", (
        (231, 77), (250, 256), (65, 235), (253, 437),
        (442, 276), (382, 119), (160, 354), (395, 418),
    )),
}
SHIP_RADIUS, STAR_RADIUS, MOON_RADIUS = 8, 11, 18
SPEED = 205
HZ = 120
SECOND = 1_000_000_000
MAX_FRAME_NS = SECOND // 10
ROUND_TICKS = 30 * HZ
SHIELD_TICKS = 2 * HZ
DIRECTIONS = {"left", "right", "up", "down", "a", "d", "w", "s"}
KEYS = DIRECTIONS | {"space", "p", "r", "g"}


class Phase(Enum):
    READY = auto()
    PLAYING = auto()
    PAUSED = auto()
    WON = auto()
    CRASHED = auto()
    TIMEOUT = auto()


def orbit(radius, angle):
    return CENTER[0] + radius * cos(angle), CENTER[1] + radius * sin(angle)


ORBITS = ((88, 1.75, 0), (164, -1.16, 2.2))


def moon_positions(tick):
    return tuple(orbit(r, start + rate * tick / HZ) for r, rate, start in ORBITS)


def touches(start, end, other_start, other_end, radius):
    """Closest approach of two discs moving along this tick's segments."""
    x, y = start[0] - other_start[0], start[1] - other_start[1]
    # If both relative endpoints lie beyond one side of the contact box,
    # the entire segment misses. Only close passes require projection.
    x1 = end[0] - other_end[0]
    if x > radius and x1 > radius or x < -radius and x1 < -radius:
        return False
    y1 = end[1] - other_end[1]
    if y > radius and y1 > radius or y < -radius and y1 < -radius:
        return False
    dx, dy = x1 - x, y1 - y
    length_sq = dx * dx + dy * dy
    t = max(0, min(1, -(x * dx + y * dy) / length_sq)) if length_sq else 0
    return (x + t * dx) ** 2 + (y + t * dy) ** 2 <= radius ** 2


def direction(keys):
    # Treat aliases as one axis so releasing A while Left is held still steers.
    x = int("right" in keys or "d" in keys) - int("left" in keys or "a" in keys)
    y = int("down" in keys or "s" in keys) - int("up" in keys or "w" in keys)
    return x, y


class Replay:
    """One fixed-size slot per simulation tick, including the launch pose."""

    pose = Struct("=ddbb")  # x, y and the two components of the ship's heading
    capacity = (ROUND_TICKS + 1) * pose.size

    def __init__(self):
        self._data = bytearray(self.capacity)
        self.controls = bytearray()
        self.record(0, SPAWN, (0, -1))

    def record(self, tick, position, heading):
        self.pose.pack_into(self._data, tick * self.pose.size, *position, *heading)
        self.last_tick = tick

    def at(self, tick):
        if 0 <= tick <= self.last_tick:
            x, y, dx, dy = self.pose.unpack_from(self._data, tick * self.pose.size)
            return (x, y), (dx, dy)
        return None


class Game:
    def __init__(self, course="twin"):
        self.course = course
        self.name, self.route = COURSES[course]
        self.held = set()
        self.best = 0
        self.best_run = None
        self.rival = None
        self.ghost_enabled = False
        self._reset_round()
        self.phase = Phase.READY

    @property
    def ghost_pose(self):
        if self.ghost_enabled and (self.rival or self.best_run) and self.phase in (Phase.PLAYING, Phase.PAUSED):
            return (self.rival or self.best_run).at(self.ticks)
        return None

    @property
    def score(self):
        bonus = 0
        if self.phase == Phase.WON:
            bonus = 50 * self.hull + 10 * ((ROUND_TICKS - self.ticks) // HZ)
        return 100 * self.collected + bonus

    def press(self, key):
        if key in self.held or key not in KEYS:
            return
        self.held.add(key)
        can_launch = self.phase not in (Phase.PLAYING, Phase.PAUSED)
        if key == "r" or (key == "space" and can_launch):
            self._reset_round()
            self._attempt = Replay()
            self.phase = Phase.PLAYING
        elif key == "g":
            self.ghost_enabled = not self.ghost_enabled
        elif key in ("p", "space"):
            if self.phase == Phase.PAUSED:
                self.phase = Phase.PLAYING
            elif self.phase == Phase.PLAYING and key == "p":
                self.phase = Phase.PAUSED

    def _reset_round(self):
        self._attempt = None
        self.position = SPAWN
        self.heading = (0, -1)
        self.moons = moon_positions(0)
        self.hull = 3
        self.collected = self.ticks = self.remainder = self.shield = 0

    def release(self, key):
        self.held.discard(key)

    def blur(self):
        self.held.clear()
        if self.phase == Phase.PLAYING:
            self.phase = Phase.PAUSED

    def advance(self, elapsed_ns):
        if self.phase != Phase.PLAYING:
            return
        # Keep fractional ticks across frames. Drop excess wall time after a stall.
        elapsed_ns = max(0, min(elapsed_ns, MAX_FRAME_NS))
        steps, self.remainder = divmod(self.remainder + elapsed_ns * HZ, SECOND)
        dx, dy = direction(self.held)
        for _ in range(steps):
            self._record_step(dx, dy)
            if self.phase != Phase.PLAYING:
                break

    def _record_step(self, dx, dy):
        self._step(dx, dy)
        # One ASCII digit per fixed tick, including stationary frames.
        self._attempt.controls.append(ord("4") + dx + 3 * dy)
        self._attempt.record(self.ticks, self.position, self.heading)
        if self.phase != Phase.PLAYING:
            if self.phase == Phase.WON and self.score > self.best:
                self.best_run = self._attempt
            self._attempt = None
            self.best = max(self.best, self.score)

    def _step(self, dx, dy):
        start, old_moons = self.position, self.moons
        self.ticks += 1
        if dx or dy:
            self.heading = dx, dy
            distance = SPEED / (HZ * hypot(dx, dy))
            x, y = self.position
            # The diagonal corners of the triangular ship extend past its hit disc.
            self.position = (
                max(LEFT + 12, min(RIGHT - 12, x + dx * distance)),
                max(TOP + 12, min(BOTTOM - 12, y + dy * distance)),
            )
        self.moons = moon_positions(self.ticks)
        self.shield = max(0, self.shield - 1)
        if not self.shield and (
            touches(start, self.position, old_moons[0], self.moons[0], SHIP_RADIUS + MOON_RADIUS)
            or touches(start, self.position, old_moons[1], self.moons[1], SHIP_RADIUS + MOON_RADIUS)
        ):
            self.hull -= 1
            if not self.hull:
                self.phase = Phase.CRASHED
                return
            self.shield = SHIELD_TICKS
        star = self.route[self.collected]
        if touches(start, self.position, star, star, SHIP_RADIUS + STAR_RADIUS):
            self.collected += 1
            if self.collected == len(self.route):
                self.phase = Phase.WON
                return
        if self.ticks >= ROUND_TICKS:
            self.phase = Phase.TIMEOUT

    def export_win(self):
        if not self.best_run:
            raise ValueError("Finish a course first.")
        return f"MM1:{self.course}:" + self.best_run.controls.decode("ascii") + "\n"


def replay_flight(text):
    """Simulate the key sequence. The file cannot supply a score or a pose."""
    parts = text.rstrip("\r\n").split(":")
    if len(parts) != 3 or parts[0] != "MM1" or parts[1] not in COURSES:
        raise ValueError("Choose a MoonMoon flight.")
    controls = parts[2]
    if not 0 < len(controls) <= ROUND_TICKS:
        raise ValueError("Invalid flight length.")
    game = Game(parts[1])
    game.press("space")
    for code in controls:
        if not "0" <= code <= "8" or game.phase != Phase.PLAYING:
            raise ValueError("Invalid control sequence.")
        y, x = divmod(ord(code) - ord("0"), 3)
        game._record_step(x - 1, y - 1)
    if game.phase != Phase.WON:
        raise ValueError("This flight did not complete the course.")
    return game

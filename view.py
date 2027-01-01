"""Retained Canvas drawing for MoonMoon, in a 500-unit square."""

from math import hypot
from random import Random

from game import (BOTTOM, CENTER, HZ, LEFT, MOON_RADIUS, ORBITS, Phase, RIGHT,
                  ROUND_TICKS, SHIELD_TICKS, SIZE, STAR_RADIUS, TOP)

SPACE = "#080f20"
PANEL = "#111e37"
WHITE = "#edf6ff"
MUTED = "#a3b8d6"
GOLD = "#ffcf62"
MINT = "#66f5dc"
CORAL = "#ff786f"
LILAC = "#b6afe8"


def _offsets(dx, dy):
    # Rotate the original (45,80), (50,70), (55,80) about (50,75).
    length = hypot(dx, dy)
    return tuple(((-dy * u - dx * v) / length, (dx * u - dy * v) / length)
                 for u, v in ((-5, 5), (0, -5), (5, 5)))


HEADINGS = {(dx, dy): _offsets(dx, dy)
            for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy}


def triangle(x, y, heading, scale=1):
    (a, b), (c, d), (e, f) = HEADINGS[heading]
    return (x + scale * a, y + scale * b, x + scale * c,
            y + scale * d, x + scale * e, y + scale * f)


def box(x, y, radius):
    return x - radius, y - radius, x + radius, y + radius


class Scene:
    def __init__(self, canvas):
        self.canvas = canvas
        self.scale = 1
        self.origin = (0, 0)
        self.fonts = {}
        self.positions = {}
        self.last_pose = self.last_phase = self.last_hud = None
        self.last_shield = 0
        self.last_ghost = self.last_status = None
        self._sky()
        self._sprites()
        self._panel()

    def _text(self, x, y, size, color, text="", tag="hud"):
        item = self.canvas.create_text(x, y, text=text, fill=color, tags=tag,
                                       font=("Arial", -size, "bold"))
        self.fonts[item] = size
        return item

    def _sky(self):
        c = self.canvas
        c.create_rectangle(LEFT, TOP, RIGHT, BOTTOM, fill="#0c162b", outline="#304464")
        stars = Random(75)
        for _ in range(68):
            x, y = stars.randrange(18, 482), stars.randrange(56, 456)
            c.create_oval(*box(x, y, 1), fill=stars.choice(("#243a59", "#425678")),
                          outline="")
        for radius, _, _ in ORBITS:
            c.create_oval(*box(*CENTER, radius), outline="#2e4361")
        c.create_oval(*box(*CENTER, 29), fill="#203554", outline="")
        c.create_oval(*box(260, 249, 26), fill="#0c162b", outline="")
        self.hud = []
        for x, label, color in ((61, "STARS", GOLD), (188, "SCORE", WHITE),
                                (313, "TIME", WHITE), (439, "HULL", MINT)):
            self._text(x, 13, 11, MUTED, label)
            self.hud.append(self._text(x, 33, 20, color))
        self.controls = self._text(158, 481, 12, MUTED,
                                   "Arrows / WASD   Fly      P   Pause      R   Restart")
        self.ghost_label = self._text(400, 481, 12, LILAC)

    def _sprites(self):
        c = self.canvas
        # Keep every solid game object above the hollow replay.
        self.ghost = c.create_polygon(*triangle(0, 0, (0, -1)), fill="", outline=LILAC,
                                      state="hidden")
        for index in range(len(ORBITS)):
            tag = f"moon{index}"
            c.create_oval(*box(0, 0, MOON_RADIUS), fill=CORAL, outline="#ffbfa6", tags=tag)
            for x, y, r in ((-6, -4, 5), (6, 6, 4), (6, -8, 2)):
                c.create_oval(*box(x, y, r), fill="#c94e5b", outline="", tags=tag)
        c.create_oval(*box(0, 0, 22), outline="#b68b44", tags="star")
        r = STAR_RADIUS
        c.create_polygon(0, -r, 4, -4, r, 0, 4, 4, 0, r, -4, 4, -r, 0, -4, -4,
                         fill=GOLD, outline="#fff2b4", tags="star")
        c.create_arc(*box(0, 0, 15), style="arc", start=90, outline=MINT,
                     width=2, tags="shield", state="hidden")
        self.ship = c.create_polygon(*triangle(0, 0, (0, -1)), fill=MINT, outline=WHITE)

    def _panel(self):
        c = self.canvas
        c.create_rectangle(56, 135, 444, 376, fill=PANEL, outline="#435c81", tags="panel")
        c.create_line(208, 135, 292, 135, fill=MINT, width=3, tags="panel")
        self._text(250, 162, 12, MINT, "M O O N M O O N", "panel")
        self.title = self._text(250, 202, 37, WHITE, tag="panel")
        self.detail = self._text(250, 246, 16, GOLD, tag="panel")
        self.hint = self._text(250, 273, 14, MUTED, tag="panel")
        c.create_rectangle(139, 308, 361, 350, fill=MINT, outline="", tags="panel")
        self.action = self._text(250, 329, 15, SPACE, tag="panel")

    def resize(self, width, height):
        scale = min(width, height) / SIZE
        if scale <= 0:
            return
        origin = ((width - SIZE * scale) / 2, (height - SIZE * scale) / 2)
        ratio = scale / self.scale
        self.canvas.scale("all", 0, 0, ratio, ratio)
        self.canvas.move("all", origin[0] - ratio * self.origin[0],
                         origin[1] - ratio * self.origin[1])
        if scale != self.scale:
            for item, size in self.fonts.items():
                self.canvas.itemconfigure(item, font=("Arial", -max(1, round(scale * size)), "bold"))
        self.scale, self.origin = scale, origin

    def _move(self, tag, position):
        x, y = self.positions.get(tag, (0, 0))
        if position != (x, y):
            self.canvas.move(tag, (position[0] - x) * self.scale,
                             (position[1] - y) * self.scale)
            self.positions[tag] = position

    def _place_ship(self, item, pose, size):
        (x, y), heading = pose
        self.canvas.coords(item, *triangle(self.origin[0] + x * self.scale,
                                           self.origin[1] + y * self.scale,
                                           heading, size * self.scale))

    def _draw_ghost(self, game):
        pose = game.ghost_pose
        if pose != self.last_ghost:
            if pose is None:
                self.canvas.itemconfigure(self.ghost, state="hidden")
            else:
                self._place_ship(self.ghost, pose, 1.4)
                if self.last_ghost is None:
                    self.canvas.itemconfigure(self.ghost, state="normal")
            self.last_ghost = pose

        status = "G   Ghost on" if game.ghost_enabled else "G   Ghost off"
        if not (game.rival or game.best_run) and game.ghost_enabled:
            status += " · Win first"
        elif (game.rival or game.best_run) and not game.ghost_enabled:
            status += " · Ready"
        elif game.ghost_enabled and game.phase in (Phase.PLAYING, Phase.PAUSED) and pose is None:
            status += " · Finished"
        elif game.rival:
            status += " · Rival"
        if status != self.last_status:
            self.canvas.itemconfigure(self.ghost_label, text=status)
            self.last_status = status

    def draw(self, game):
        c = self.canvas
        self._draw_ghost(game)
        for i, moon in enumerate(game.moons):
            self._move(f"moon{i}", moon)
        self._move("star", game.route[min(game.collected, len(game.route) - 1)])
        if game.shield != self.last_shield:
            c.itemconfigure("shield", state="normal" if game.shield else "hidden",
                            extent=359.9 * game.shield / SHIELD_TICKS)
            self.last_shield = game.shield
        if game.shield:
            self._move("shield", game.position)
        pose = game.position, game.heading
        if pose != self.last_pose:
            self._place_ship(self.ship, pose, 1.6)
            self.last_pose = pose

        tenths = ((ROUND_TICKS - game.ticks) * 10 + HZ - 1) // HZ
        hud = (f"{game.collected} / {len(game.route)}", f"{game.score:04}",
               f"{tenths // 10}.{tenths % 10}", str(game.hull))
        if hud != self.last_hud:
            for i, value in enumerate(hud):
                if not self.last_hud or value != self.last_hud[i]:
                    c.itemconfigure(self.hud[i], text=value)
            self.last_hud = hud
        if game.phase != self.last_phase:
            self._show_phase(game)
            self.last_phase = game.phase

    def _show_phase(self, game):
        phase = game.phase
        self.canvas.itemconfigure("star", state="hidden" if phase == Phase.WON else "normal")
        if phase == Phase.PLAYING:
            self.canvas.itemconfigure("panel", state="hidden")
            return
        if phase == Phase.READY:
            title = game.name
            detail = f"Catch {len(game.route)} gold stars in {ROUND_TICKS // HZ} seconds."
            hint = "Dodge the red moons. Three hits end the flight."
            action = "Launch"
        elif phase == Phase.PAUSED:
            title, detail = "Paused", "Flight suspended"
            hint, action = "Use the arrows or WASD to steer.", "Resume"
        else:
            title = {Phase.WON: "Orbit complete", Phase.CRASHED: "Hull lost",
                     Phase.TIMEOUT: "Time's up"}[phase]
            detail = f"Score   {game.score}      /      Best   {game.best}"
            hint = ("E saves your best flight." if phase == Phase.WON else
                    f"You caught {game.collected} of {len(game.route)} stars.")
            action = "Fly again"
        for item, text in ((self.title, title), (self.detail, detail),
                           (self.hint, hint), (self.action, f"SPACE     {action}")):
            self.canvas.itemconfigure(item, text=text)
        self.canvas.itemconfigure("panel", state="normal")

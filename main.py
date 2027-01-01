"""Run MoonMoon with python main.py."""

from time import perf_counter_ns

from game import KEYS, SECOND, SIZE, Game, Phase
from view import SPACE, Scene

FRAME_NS = SECOND // 60
MILLISECOND = 1_000_000


class Flight:
    def __init__(self, root, scene, clock=perf_counter_ns):
        self.root, self.scene, self.clock = root, scene, clock
        self.game = Game()
        self.last = self.deadline = clock()
        self.timer = None
        self.releases = {}
        scene.draw(self.game)

    def _advance(self):
        now = self.clock()
        self.game.advance(now - self.last)
        self.last = now

    def _present(self):
        self.scene.draw(self.game)
        if self.game.phase != Phase.PLAYING:
            if self.timer is not None:
                self.root.after_cancel(self.timer)
                self.timer = None
            return
        if self.timer is None:
            # Account for rendering work and timer jitter, skipping missed draws.
            now = self.clock()
            self.deadline += FRAME_NS
            if self.deadline <= now:
                self.deadline = now + FRAME_NS
            delay = (self.deadline - now + MILLISECOND - 1) // MILLISECOND
            self.timer = self.root.after(delay, self.frame)

    def frame(self):
        self.timer = None
        self._advance()
        self._present()

    def press(self, key):
        if key in self.releases:
            self.root.after_cancel(self.releases.pop(key))
        if key in self.game.held or key not in KEYS:
            return
        # Integrate up to each input edge using the previous set of held keys.
        phase = self.game.phase
        self._advance()
        self.game.press(key)
        if self.game.phase != phase or key in ("r", "g"):
            if self.timer is None:
                self.deadline = self.last
            self._present()

    def release(self, key):
        if key in self.game.held and key not in self.releases:
            # Some Tk platforms send a release/press pair on every auto-repeat.
            self.releases[key] = self.root.after_idle(self._release, key)

    def _release(self, key):
        self.releases.pop(key)
        phase = self.game.phase
        self._advance()
        self.game.release(key)
        if self.game.phase != phase:
            self._present()

    def blur(self):
        for callback in self.releases.values():
            self.root.after_cancel(callback)
        self.releases.clear()
        self._advance()
        self.game.blur()
        self._present()


def main():
    import tkinter as tk

    root = tk.Tk()
    root.title("MoonMoon  /  Twin Orbits")
    root.minsize(400, 400)
    canvas = tk.Canvas(root, width=SIZE, height=SIZE, bg=SPACE, highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    scene = Scene(canvas)
    flight = Flight(root, scene)
    canvas.bind("<Configure>", lambda e: scene.resize(e.width, e.height))
    root.bind("<KeyPress>", lambda e: flight.press(e.keysym.lower()))
    root.bind("<KeyRelease>", lambda e: flight.release(e.keysym.lower()))
    root.bind("<FocusOut>", lambda e: flight.blur())
    root.mainloop()


if __name__ == "__main__":
    main()

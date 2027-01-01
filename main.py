"""Run MoonMoon with python main.py."""

from time import perf_counter_ns

from game import COURSES, KEYS, ROUND_TICKS, SECOND, SIZE, Game, Phase, replay_flight
from view import SPACE, Scene

FRAME_NS = SECOND // 60
MILLISECOND = 1_000_000


class Flight:
    def __init__(self, root, scene, clock=perf_counter_ns, game=None):
        self.root, self.scene, self.clock = root, scene, clock
        self.game = game or Game()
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
    import argparse
    import tkinter as tk
    from tkinter import filedialog, messagebox

    parser = argparse.ArgumentParser(description="Catch all eight stars in 30 seconds.")
    settings = parser.add_mutually_exclusive_group()
    settings.add_argument("--course", choices=COURSES, default="twin")
    settings.add_argument("--race", metavar="FILE", help="race a saved winning .flight")
    args = parser.parse_args()
    game = Game(args.course)
    label = game.name
    if args.race:
        try:
            with open(args.race, "rb") as source:
                raw = source.read(ROUND_TICKS + 65)
            if len(raw) > ROUND_TICKS + 64:
                raise ValueError("Flight file too large.")
            rival = replay_flight(raw.decode("ascii"))
        except (ValueError, OSError) as error:
            parser.error(str(error))
        game = Game(rival.course)
        game.rival = rival.best_run
        game.ghost_enabled = True
        label = f"{game.name}  /  Rival {rival.score}"

    root = tk.Tk()
    root.title(f"MoonMoon  /  {label}")

    def save_best():
        if game.phase == Phase.PLAYING:
            return
        if not game.best_run:
            messagebox.showinfo("Save flight", "Finish the course to save your own best flight.")
            return
        path = filedialog.asksaveasfilename(title="Choose a new file", defaultextension=".flight",
                                            filetypes=[("MoonMoon flight", "*.flight")],
                                            initialfile=game.course + ".flight", confirmoverwrite=False)
        if path:
            try:
                with open(path, "xb") as target:
                    target.write(game.export_win().encode("ascii"))
            except FileExistsError:
                messagebox.showerror("Save flight", "Choose a new filename. Existing files are kept.")
            except OSError as error:
                messagebox.showerror("Save flight", str(error))

    def key_down(event):
        key = event.keysym.lower()
        if key == "e":
            save_best()
        else:
            flight.press(key)

    root.minsize(400, 400)
    canvas = tk.Canvas(root, width=SIZE, height=SIZE, bg=SPACE, highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    scene = Scene(canvas)
    flight = Flight(root, scene, game=game)
    canvas.bind("<Configure>", lambda e: scene.resize(e.width, e.height))
    root.bind("<KeyPress>", key_down)
    root.bind("<KeyRelease>", lambda e: flight.release(e.keysym.lower()))
    root.bind("<FocusOut>", lambda e: flight.blur())
    root.mainloop()


if __name__ == "__main__":
    main()

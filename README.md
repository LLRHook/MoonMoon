# MoonMoon · Orbital time trials

Fly the original triangle through a pair of orbiting red moons. Catch all **eight gold stars in 30 seconds**. Each pickup lights the next star on the same course, so you can practice a faster route.

## Play

**Desktop** · Run `python main.py` for Twin Orbits, or `python main.py --course sling` for Slingshot. Use Python 3.8+ and Tkinter. The game uses only the standard library and draws every shape on the Canvas. Both courses run offline and silently.

**Browser** · Run `python -B pack.py MoonMoon.html` with a fresh filename. Open that single file on a computer or phone. No server or Tk installation is needed for the browser build. After launch, use the keys below or press anywhere in the field and drag to steer. Release to stop. Choose **Watch flight** to see the example pilot finish. A split prefixed by + means you reached that star later than the selected flight.

### Desktop keys

| Key | Action |
| --- | --- |
| Space | Launch, resume, or fly again after a result |
| Arrows or WASD | Hold to steer. Combine two directions to fly diagonally. |
| P | Pause or resume. Losing focus also pauses the flight. |
| R | Restart immediately |
| G | Toggle the selected ghost. The default is your personal best. |
| E | Save a win to a new file between flights or while paused. |

Each moon hit costs one hull point. The shrinking mint ring gives you two seconds of protection. Three hits or an expired clock ends the flight.

Each star earns 100 points. Finish the course for 50 more per remaining hull point and 10 per whole second left. Your best completed round stays on screen after each result until you close the game.

## Race your best flight

Win once, then press **G** and launch again. The hollow lavender triangle follows your highest-scoring win. It pauses with you, disappears at its finish and can never collect stars or cause damage. Toggle it mid-flight to see where you were at that instant. Ties keep the earlier run.

Select **Save best** in the browser or press **E** on the desktop to export your highest-scoring win. Choose **Open flight** or run `python main.py --race twin.flight` to load a rival. The course and one steering digit per simulated tick are all that travel in a `.flight` file. Both versions replay the controls to check that the ship finished the course and recalculate its score.

An imported flight is a separate target. Watching or importing it never awards a personal record. Desktop race mode follows that rival until you start the program again. The browser lets you switch targets and courses between flights. In the browser, press Space to launch or pause, or use P to pause and resume. A focused button responds to Space normally. All unsaved best flights disappear on close.

## Headless checks

```sh
python -B -m unittest -v
python -B benchmark.py
```

The optional cross-runtime test uses Node 22+ when available. It compares browser motion, contacts, hull, invulnerability, star count and scoring with the Python version on the same control sequences, including two winning routes.

The benchmark checks the old and new triangle coordinates before timing four headings. It also times the same simulated 30-second flight with the ghost off and on, counts Canvas calls and reports the pose capacity of two replay buffers. Each flight additionally records up to 3,600 steering digits. Loading a rival adds a separate buffer. A counting Canvas stands in for Tk. Actual frame rate depends on Tk and the display.

Physics runs at 120 steps per second with a 60 Hz drawing target. A stall advances the game by at most 100 ms per update so you can recover without a large jump.

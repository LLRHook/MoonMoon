# MoonMoon · Twin Orbits

Fly the original triangle through a pair of orbiting red moons. Catch all **eight gold stars in 30 seconds**. Each pickup lights the next star on the same course, so you can practice a faster route.

Run `python main.py` with Python 3.8+ and Tkinter. The game uses only the standard library and draws every shape on the Canvas. It runs offline and silently.

| Key | Action |
| --- | --- |
| Space | Launch, resume, or fly again after a result |
| Arrows or WASD | Hold to steer. Combine two directions to fly diagonally. |
| P | Pause or resume. Losing focus also pauses the flight. |
| R | Restart immediately |
| G | Toggle the personal-best ghost at any time (off by default). |

Each moon hit costs one hull point. The shrinking mint ring gives you two seconds of protection. Three hits or an expired clock ends the flight.

Each star earns 100 points. Finish the course for 50 more per remaining hull point and 10 per whole second left. Your best completed round stays on screen after each result until you close the game.

## Race your best flight

Win once, then press **G** and launch again. The hollow lavender triangle follows your highest-scoring win. It pauses with you, disappears at its finish and can never collect stars or cause damage. Toggle it mid-flight to see where you were at that instant. Ties keep the earlier run.

Only simulated positions and headings are kept in memory for the current attempt and one winning replay. Closing the game clears both.

## Headless checks

```sh
python -B -m unittest -v
python -B benchmark.py
```

The benchmark checks the old and new triangle coordinates before timing four headings. It also times the same simulated 30-second flight with the ghost off and on, counts Canvas calls and reports the replay memory limit. A counting Canvas stands in for Tk. Actual frame rate depends on Tk and the display.

Physics runs at 120 steps per second with a 60 Hz drawing target. A stall advances the game by at most 100 ms per update so you can recover without a large jump.

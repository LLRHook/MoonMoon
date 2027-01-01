'use strict';

// The desktop and browser share one ASCII steering digit per fixed 120 Hz
// tick. Reconstruct all positions, collision outcomes and scores locally.
function simulation(config) {
  const { moon, ship, star, hz, speed, deadline, shield, spawn, courses, bounds, center, orbits } = config;
  const [left, top, right, bottom] = bounds;
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  function orbit(tick) {
    return orbits.map(([r, rate, offset]) => {
      const angle = offset + rate * tick / hz;
      return [center[0] + r * Math.cos(angle), center[1] + r * Math.sin(angle)];
    });
  }

  function contact(a, b, c, d, radius) {
    const x = a[0] - c[0], y = a[1] - c[1];
    const dx = b[0] - d[0] - x, dy = b[1] - d[1] - y;
    const span = dx * dx + dy * dy;
    const t = span ? clamp(-(x * dx + y * dy) / span, 0, 1) : 0;
    return (x + dx * t) ** 2 + (y + dy * t) ** 2 <= radius * radius;
  }

  class Flight {
    constructor(course) {
      if (!Object.hasOwn(courses, course)) throw new Error('Unknown course.');
      this.course = course;
      this.route = courses[course].route;
      this.pos = spawn;
      this.facing = [0, -1];
      this.moons = orbit(0);
      this.status = 'flying';
      this.ticks = this.shield = 0;
      this.hull = 3;
      this.splits = [];
      this.controls = '';
    }

    get score() {
      const bonus = this.status === 'won' ? 50 * this.hull + 10 * Math.floor((deadline - this.ticks) / hz) : 0;
      return this.splits.length * 100 + bonus;
    }

    step(dx, dy) {
      if (this.status !== 'flying') return;
      const from = this.pos, old = this.moons;
      ++this.ticks;
      this.controls += String(4 + dx + dy * 3);
      if (dx || dy) {
        this.facing = [dx, dy];
        const amount = speed / (hz * Math.sqrt(dx * dx + dy * dy));
        this.pos = [clamp(from[0] + dx * amount, left + 12, right - 12),
                    clamp(from[1] + dy * amount, top + 12, bottom - 12)];
      }
      this.moons = orbit(this.ticks);
      this.shield = Math.max(this.shield - 1, 0);
      if (!this.shield && this.moons.some((m, i) => contact(from, this.pos, old[i], m, ship + moon))) {
        this.hull--;
        if (!this.hull) {
          this.status = 'crashed';
          return;
        }
        this.shield = shield;
      }
      const target = this.route[this.splits.length];
      if (contact(from, this.pos, target, target, ship + star)) {
        this.splits.push(this.ticks);
        if (this.splits.length === this.route.length) {
          this.status = 'won';
          return;
        }
      }
      if (this.ticks === deadline) this.status = 'timeout';
    }

    follow(steering) {
      const value = Number(steering[this.ticks]);
      this.step(value % 3 - 1, Math.floor(value / 3) - 1);
    }

    export() {
      if (this.status !== 'won') throw new Error('Finish a flight first.');
      return 'MM1:' + this.course + ':' + this.controls + '\n';
    }
  }

  function load(text) {
    const bad = 'Choose a complete MoonMoon .flight file.';
    if (text.length > deadline + 64) throw new Error(bad);
    const match = /^MM1:([a-z]+):([0-8]+)[\r\n]*$/.exec(text);
    if (!match || match[2].length > deadline) throw new Error(bad);
    const game = new Flight(match[1]);
    const steering = match[2];
    while (game.ticks < steering.length && game.status === 'flying') game.follow(steering);
    if (game.status !== 'won' || game.ticks !== steering.length) throw new Error(bad);
    return game;
  }

  return { Flight, load };
}

if (typeof module !== 'undefined') module.exports = simulation;

'use strict';

const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { config, cases } = JSON.parse(readFileSync(0, 'utf8'));
const { Flight, load } = require('./flight.js')(config);
let ticks = 0;

for (const { course, controls, rows } of cases) {
  const game = new Flight(course);
  for (const [x, y, dx, dy, hull, shield, stars, score, state] of rows) {
    game.follow(controls);
    assert.ok(Math.hypot(x - game.pos[0], y - game.pos[1]) < 1e-9);
    assert.deepEqual(game.facing, [dx, dy]);
    assert.deepEqual([game.hull, game.shield, game.splits.length, game.score], [hull, shield, stars, score]);
    assert.equal(game.status, state === 'playing' ? 'flying' : state);
    ++ticks;
  }
  if (game.status === 'won') {
    const { flight } = config.courses[course];
    assert.equal(game.export(), flight);
    assert.equal(load(flight).export(), flight);
    assert.throws(() => load(flight.trim() + '0'));
    assert.throws(() => load(flight.slice(0, -2)));
  } else {
    assert.throws(() => game.export());
  }
}
for (const raw of ['MM1:sling:4', 'MM1:x:7', 'MM1:twin:9', 'MM1:twin:' + '4'.repeat(4000)]) {
  assert.throws(() => load(raw));
}
console.log(cases.length, 'runs and', ticks, 'fixed ticks matched the desktop rules.');

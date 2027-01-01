'use strict';

const byId = id => document.getElementById(id);
const text = (id, value) => {
  const node = byId(id);
  if (node.textContent !== String(value)) node.textContent = value;
};
const { Flight, load } = simulation(rules);
const sky = byId('sky');
const screenView = display(sky, rules);
const courseMenu = byId('course');
const rivalMenu = byId('target');
const start = byId('start');
const watch = byId('watch');
const file = byId('flight');
const best = new Map(), pilots = new Map(), rivals = new Map();
const pressed = new Set();
let game, ghost, reference, opponent, mode = 'ready', ghostOn = false, demo = false, pad = null;
let last = 0, fraction = 0, frame = null, ticket = 0;
const active = () => mode === 'running' || mode === 'paused';
const seconds = ticks => (ticks / rules.hz).toFixed(2) + ' s';
const stats = flight => flight ? flight.score + ' · ' + seconds(flight.ticks) : '—';

function options() {
  const id = courseMenu.value;
  const own = best.get(id), rival = rivals.get(id);
  byId('save').disabled = !own;
  text('best', stats(own));
  rivalMenu.querySelector('[value=own]').disabled = !own;
  rivalMenu.querySelector('[value=rival]').disabled = !rival;
  if (rivalMenu.selectedOptions[0]?.disabled) rivalMenu.value = 'pilot';
  opponent = { pilot: pilots.get(id), own, rival }[rivalMenu.value];
  text('mark', stats(opponent));
}

function controls() {
  const running = mode === 'running';
  courseMenu.disabled = rivalMenu.disabled = byId('import').disabled = active();
  text('start', running ? 'Pause' : mode === 'paused' ? 'Resume' : mode === 'ready' ? 'Launch' : 'Fly again');
  text('retry', demo || mode === 'paused' ? 'End flight' : 'Restart');
  text('toggle', ghostOn ? 'Ghost on' : 'Ghost off');
  byId('toggle').setAttribute('aria-pressed', ghostOn);
  byId('toggle').disabled = demo;
  watch.disabled = active();
  const overlay = !running && mode !== 'ready';
  byId('veil').hidden = !overlay;
  const title = {
    paused: 'Paused', won: demo ? 'Replay complete' : 'Orbit complete',
    timeout: 'Time’s up', crashed: 'Hull lost'
  }[mode];
  const detail = mode === 'paused' ? 'Resume when ready.' :
    game.splits.length + ' stars · ' + game.score + ' points · ' + seconds(game.ticks);
  if (overlay) {
    text('headline', title);
    text('details', detail);
  }
  text('status', overlay ? title + '. ' + detail : demo ? 'Watching a replay.' :
    mode === 'running' ? 'Flight started.' : rules.courses[game.course].name + ' ready.');
}

function paint() {
  const count = game.splits.length;
  text('stars', count + ' / ' + game.route.length);
  text('hull', game.hull + ' / 3');
  text('score', String(game.score).padStart(4, '0'));
  const tenths = Math.ceil((rules.deadline - game.ticks) * 10 / rules.hz);
  text('time', (tenths / 10).toFixed(1));
  let delta = mode === 'ready' ? 'Ready to fly' : 'First star ahead';
  if (demo) delta = 'Watching replay';
  else if (count) {
    const gap = game.splits[count - 1] - reference.splits[count - 1];
    delta = 'Star ' + count + (gap === 0 ? ' · Level' : ' · ' + (gap > 0 ? '+' : '−') + seconds(Math.abs(gap)));
  }
  text('delta', delta);
  // Seek only if visible. G can reveal a replay halfway through a run.
  if (ghost && ghostOn) {
    while (ghost.ticks < game.ticks && ghost.status === 'flying') ghost.follow(reference.controls);
  }
  screenView.render(game, ghostOn ? ghost : null, pad);
}

function stopFrames() {
  if (frame !== null) cancelAnimationFrame(frame);
  frame = null;
  pressed.clear();
  pad = null;
}

function reset() {
  stopFrames();
  ++ticket;
  fraction = 0;
  game = new Flight(courseMenu.value);
  ghost = null;
  demo = false;
  mode = 'ready';
  options();
  controls();
  paint();
}

function finish() {
  stopFrames();
  mode = game.status;
  const previous = best.get(game.course);
  if (!demo && mode === 'won' && (!previous || game.score > previous.score)) {
    best.set(game.course, game);
    text('notice', 'New personal best. Choose Save best to keep this flight.');
  }
  // Compare the final split against the original opponent even if this
  // run just set a new personal record.
  paint();
  options();
  controls();
}

function steer() {
  const held = (a, b) => Number(pressed.has(a) || pressed.has(b));
  return pad ? [pad.dx, pad.dy] :
    [held('arrowright', 'd') - held('arrowleft', 'a'), held('arrowdown', 's') - held('arrowup', 'w')];
}

function advance() {
  if (mode !== 'running') return;
  const now = performance.now();
  fraction += Math.min(100, Math.max(0, now - last)) * rules.hz;
  last = now;
  const [dx, dy] = steer();
  while (fraction >= 1000) {
    fraction -= 1000;
    if (demo) game.follow(reference.controls);
    else game.step(dx, dy);
    if (game.status !== 'flying') {
      finish();
      return;
    }
  }
}

function draw() {
  frame = null;
  advance();
  if (mode !== 'running') return;
  paint();
  frame = requestAnimationFrame(draw);
}

function begin(watching) {
  reset();
  demo = watching;
  reference = opponent;
  if (!demo) ghost = new Flight(game.course);
  run();
  if (document.activeElement?.disabled) start.focus({ preventScroll: true });
  if (sky.getBoundingClientRect().top < 0) byId('machine').scrollIntoView({ block: 'start' });
}

function run() {
  last = performance.now();
  mode = 'running';
  controls();
  paint();
  frame = requestAnimationFrame(draw);
}

function pause() {
  advance();
  if (mode !== 'running') return;
  stopFrames();
  mode = 'paused';
  controls();
  paint();
}

function primary() {
  if (mode === 'running') pause();
  else if (mode === 'paused') run();
  else begin(false);
}

function toggle() {
  if (demo) return;
  ghostOn = !ghostOn;
  controls();
  paint();
}

start.onclick = primary;
byId('retry').onclick = () => demo || mode === 'paused' ? reset() : begin(false);
byId('toggle').onclick = toggle;
watch.onclick = () => begin(true);
courseMenu.onchange = () => {
  rivalMenu.value = 'pilot';
  text('notice', 'Choose a flight to watch or turn on the ghost to race it.');
  reset();
};
rivalMenu.onchange = () => {
  ghostOn = true;
  reset();
};

const directions = new Set(['arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'w', 'a', 's', 'd']);
document.addEventListener('keydown', e => {
  const key = e.key.toLowerCase();
  if (e.metaKey || e.ctrlKey || e.altKey || e.isComposing || e.target.matches('select, input, summary')) return;
  if (key === ' ' && e.target.matches('button')) {
    if (e.repeat) e.preventDefault();
    return;
  }
  if (directions.has(key)) {
    if (mode !== 'running' || demo) return;
    e.preventDefault();
    if (!pressed.has(key)) {
      advance();
      if (mode === 'running') pressed.add(key);
    }
    return;
  }
  if (![' ', 'p', 'r', 'g'].includes(key)) return;
  e.preventDefault();
  if (e.repeat) return;
  if (key === 'g') toggle();
  else if (key === 'r') begin(false);
  else if (key === ' ' || active()) primary();
});
document.addEventListener('keyup', e => {
  const key = e.key.toLowerCase();
  if (pressed.has(key)) {
    advance();
    pressed.delete(key);
  }
});
window.addEventListener('blur', pause);
document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });

function point(event) {
  const box = sky.getBoundingClientRect();
  return [(event.clientX - box.left) * 500 / box.width, 40 + (event.clientY - box.top) * 432 / box.height];
}
sky.onpointerdown = e => {
  if (mode !== 'running' || demo || pad || e.button !== 0) return;
  advance();
  if (mode !== 'running') return;
  e.preventDefault();
  const [x, y] = point(e);
  sky.setPointerCapture(e.pointerId);
  pad = { x, y, id: e.pointerId, dx: 0, dy: 0 };
};
sky.onpointermove = e => {
  if (pad?.id !== e.pointerId) return;
  advance();
  if (!pad) return;
  const [x, y] = point(e);
  const dx = x - pad.x, dy = y - pad.y;
  const threshold = Math.max(6, Math.hypot(dx, dy) * .38268);
  pad.dx = Math.abs(dx) > threshold ? Math.sign(dx) : 0;
  pad.dy = Math.abs(dy) > threshold ? Math.sign(dy) : 0;
};
sky.onpointerup = sky.onlostpointercapture = sky.onpointercancel = e => {
  if (pad?.id !== e.pointerId) return;
  advance();
  pad = null;
};

byId('save').onclick = () => {
  const own = best.get(game.course);
  if (!own) return;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([own.export()], { type: 'text/plain' }));
  a.download = game.course + '.flight';
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
byId('import').onclick = () => file.click();
file.onchange = async () => {
  const chosen = file.files[0];
  file.value = '';
  if (!chosen || active()) return;
  const request = ++ticket;
  try {
    if (chosen.size > rules.deadline + 64) throw new Error('Choose a smaller MoonMoon flight.');
    const raw = await chosen.text();
    if (request !== ticket) return;
    const rival = load(raw);
    rivals.set(rival.course, rival);
    courseMenu.value = rival.course;
    rivalMenu.querySelector('[value=rival]').disabled = false;
    rivalMenu.value = 'rival';
    ghostOn = true;
    reset();
    text('notice', 'Flight verified. Launch to race the imported ghost or watch its route.');
  } catch (error) {
    if (request === ticket) text('notice', error.message);
  }
};

for (const [key, course] of Object.entries(rules.courses)) {
  const pilot = load(course.flight);
  if (pilot.score !== course.score) throw new Error('The example flight differs from the desktop course.');
  pilots.set(key, pilot);
  courseMenu.add(new Option(course.name, key));
}
function resize() {
  screenView.resize();
  paint();
}
screenView.resize();
reset();
new ResizeObserver(resize).observe(sky);

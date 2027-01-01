'use strict';

// The star chart is rasterized once per display size. Draw only the ships,
// target, hazard sprites and the control stick on subsequent frames.
function display(canvas, config) {
  const { center, orbits, moon, star, shield } = config;
  const background = document.createElement('canvas');
  const scene = canvas.getContext('2d', { alpha: false });
  const tau = 2 * Math.PI;
  const mint = '#92f6dd';
  const gold = '#ffce68';
  const lilac = '#d7beff';
  const plain = '#fff6db';

  function ring(g, x, y, r, color, width = 1, end = 1) {
    g.beginPath();
    g.arc(x, y, r, -tau / 4, tau * (end - .25));
    g.lineWidth = width;
    g.strokeStyle = color;
    g.stroke();
  }

  function dot(g, x, y, r, color) {
    g.beginPath();
    g.arc(x, y, r, 0, tau);
    g.fillStyle = color;
    g.fill();
  }

  function shape(g, points, color, stroke, width = 1) {
    g.beginPath();
    points.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y));
    g.closePath();
    g.fillStyle = color;
    g.fill();
    if (stroke) {
      g.lineWidth = width;
      g.strokeStyle = stroke;
      g.stroke();
    }
  }

  function rays(g, x, y, length, color) {
    g.beginPath();
    g.moveTo(x, y - length);
    g.lineTo(x, y + length);
    g.moveTo(x - length, y);
    g.lineTo(x + length, y);
    g.lineWidth = .9;
    g.strokeStyle = color;
    g.stroke();
  }

  function chart() {
    const g = background.getContext('2d');
    g.setTransform(background.width / 500, 0, 0, background.height / 432, 0, 0);
    g.translate(0, -40);
    const wash = g.createRadialGradient(250, 256, 20, 250, 256, 325);
    wash.addColorStop(0, '#343361');
    wash.addColorStop(.54, '#242548');
    wash.addColorStop(1, '#15182f');
    g.fillStyle = wash;
    g.fillRect(0, 40, 500, 432);
    let n = 25;
    const rnd = () => (n = n * 16807 % 2147483647) / 2147483647;
    for (let i = 0; i < 310; i++) {
      const x = 500 * rnd(), y = 40 + 432 * rnd();
      dot(g, x, y, .2 + .72 * rnd(), rnd() < .55 ? '#98a0da70' : '#f3deff88');
      if (i % 37 === 0) rays(g, x, y, 2.5, '#f5eeffc9');
    }
    const [cx, cy] = center;
    for (let i = 0; i < orbits.length; ++i) {
      const [r, speed] = orbits[i];
      ring(g, cx, cy, r, '#a3a3e027', 5);
      ring(g, cx, cy, r, '#c6c8ff66', .9);
      for (let a = .36; a < tau; a += tau / 4) {
        g.save();
        g.translate(cx + Math.cos(a) * r, cy + Math.sin(a) * r);
        g.rotate(a);
        const s = Math.sign(speed);
        shape(g, [[-3, -2 * s], [0, 5 * s], [3, -2 * s]], '#c6c8ffac');
        g.restore();
      }
    }
    ring(g, cx, cy, 25, '#a8a4dd4f', 1);
    ring(g, cx, cy, 31, '#a8a4dd4f', .5);
    rays(g, cx, cy, 13, '#a9a8d0b3');
    dot(g, cx, cy, 3, '#ded1ff');
    // The rails mark the playable rectangle at the same coordinates as Tk.
    const [left, top, right, bottom] = config.bounds;
    g.setLineDash([2, 6]);
    g.strokeStyle = '#c2bcf46b';
    g.strokeRect(left, top, right - left, bottom - top);
    g.setLineDash([]);
    for (const x of [left, right]) {
      for (const y of [top, bottom]) {
        g.beginPath();
        g.moveTo(x + Math.sign(cx - x) * 12, y);
        g.lineTo(x, y);
        g.lineTo(x, y + Math.sign(cy - y) * 12);
        g.strokeStyle = '#bcb1ef';
        g.lineWidth = 1.5;
        g.stroke();
      }
    }
  }

  function resize() {
    const scale = Math.min(3, Math.max(1, canvas.clientWidth / 500 * window.devicePixelRatio));
    canvas.width = background.width = Math.round(scale * 500);
    canvas.height = background.height = Math.round(scale * 432);
    chart();
  }

  function hazard([x, y], angle) {
    scene.save();
    scene.translate(x, y);
    scene.rotate(angle);
    dot(scene, 0, 0, moon + 4, '#f4566940');
    dot(scene, 0, 0, moon, '#bf4460');
    dot(scene, -2, -2.5, moon - 2, '#fc8366');
    dot(scene, -6, -7, 5, '#d65c58');
    dot(scene, 7, 2, 3.3, '#d65c58');
    dot(scene, -7, 8, 2.5, '#d65c58');
    dot(scene, 2, -11, 1.8, '#ffd69c');
    ring(scene, 0, 0, moon, '#ffbe9b', 1.25);
    scene.restore();
  }

  function beacon([x, y], ticks) {
    const pulse = 1.6 * Math.sin(ticks * .052);
    dot(scene, x, y, star + 9 + pulse, '#ffb7522b');
    ring(scene, x, y, star + 5 + pulse, '#ffcc6ba6', .95);
    const points = [];
    for (let i = 0; i < 10; i++) {
      const radius = i % 2 ? 5.8 : star + 1;
      points.push([x + radius * Math.sin(i * tau / 10), y - radius * Math.cos(i * tau / 10)]);
    }
    shape(scene, points, gold, plain, 1.4);
  }

  function drawShip(g, color, ghost) {
    const [x, y] = g.pos;
    scene.save();
    scene.translate(x, y);
    scene.rotate(Math.atan2(g.facing[1], g.facing[0]) + Math.PI / 2);
    if (!ghost && g.ticks && g.controls.at(-1) !== '4') {
      shape(scene, [[-3, 6], [3, 6], [0, 14]], '#ffa58b');
    }
    shape(scene, [[0, -12], [9, 9], [0, 5], [-9, 9]], ghost ? '#1e1a37aa' : color, ghost ? color : plain, 1.6);
    if (!ghost) dot(scene, 0, .5, 2, '#214960');
    if (g.shield && !ghost) ring(scene, 0, 0, 16, mint, 2.5, g.shield / shield);
    scene.restore();
  }

  function render(game, ghost, pad) {
    scene.setTransform(1, 0, 0, 1, 0, 0);
    scene.drawImage(background, 0, 0);
    scene.scale(canvas.width / 500, canvas.height / 432);
    scene.translate(0, -40);
    if (game.splits.length < game.route.length) beacon(game.route[game.splits.length], game.ticks);
    game.moons.forEach((point, i) => hazard(point, (i === 0 ? 1 : -1) * game.ticks / 270));
    if (ghost && ghost.ticks === game.ticks) drawShip(ghost, lilac, true);
    drawShip(game, mint, false);
    if (pad) {
      ring(scene, pad.x, pad.y, 26, '#ffffffa8', 1.6);
      dot(scene, pad.x + pad.dx * 15, pad.y + pad.dy * 15, 9, '#ffffffaa');
    }
  }
  return { resize, render };
}

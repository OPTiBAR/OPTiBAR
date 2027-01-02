/* Home page: the mouse draws a rebar like those of the logo over the empty space, which then fades away. The bar
   stays vertical or horizontal, and bends where the mouse clearly turns. It bends like a real one: after a straight
   length, and not often. While the mouse moves diagonally, it stays straight. A bar that is long or has all its bends
   ends, and the next one laps it and goes on. When the page opens, bars draw themselves on each side,
   to show that there is something to try; they stay until the mouse draws one. Only decoration: nothing is drawn in
   the columns of the text and the menus, on narrow windows and touch screens, or for readers who prefer reduced
   motion. Loaded by conf.py. */
(function () {
  const WIDTH = 18, RADIUS = 28; // px; RADIUS is that of the axis of the bar at a bend
  const LIMIT = 36; // px from the line of the bar, where it bends at the earliest
  // the mouse turned if it went CLEAR times as far across the bar as along it in the last TURN px
  const TURN = 50, CLEAR = 2;
  const MIN_LEG = 80, MAX_BENDS = 2; // px; the straight length before a bend, and the bends of a bar
  const START = 16, MAX_LENGTH = 480, LAP = 70; // px; a bar starts after the mouse moved by START
  const HOLD = 900, FADE = 1200, OPACITY = 0.7; // ms
  const INTRO_DELAY = 500, INTRO = 2600; // ms, for the bars that draw themselves
  const INTRO_OPACITY = 0.4; // paler, as they stay beside the text
  const MARGIN = 12; // px, kept free around the text and menus
  // kept free over the full height: the text and the menus on both sides of it
  const COLUMNS = '.content, .sidebar-container, .toc-drawer:not(.no-toc)';
  const BARS = '.announcement, .mobile-header';
  const allowed = matchMedia('(min-width: 82em) and (hover: hover) and (prefers-reduced-motion: no-preference)');

  /* One rib spacing of the bars in the logo, as [distance along the bar, distance from its axis], both in bar
     widths. The holes show the page behind; the ribs stick out of the edges. */
  const PITCH = 0.68, RIB = 0.09;
  const HOLES = [
    [[0, -0.42], [0.42, -0.42], [0.52, -0.18], [0.09, -0.18]], // the window between two ribs
    [[0.47, -0.52], [0.58, -0.52], [0.68, -0.3], [0.58, -0.3]], // the rib
    [[0.12, 0.14], [0.24, 0.14], [0.3, 0.3], [0.18, 0.3]], // the rib of the other side
  ];
  const LEFT_RIB = 0.55, RIGHT_RIB = 0.3, RIB_HALF = 0.11; // where the ribs stick out along the pitch
  const BESIDE = WIDTH * (1 + 2 * RIB) + 1; // px, between the axes of two bars that lap
  const SLIT = [-0.04, 0.03], END = 0.13; // the slit along the axis, and the depth of the oval end

  const canvas = document.createElement('canvas'), context = canvas.getContext('2d');
  canvas.setAttribute('aria-hidden', 'true');
  canvas.className = 'rebar-effect';
  /* a bar: its corners and end as points, tip (the end as drawn, which follows the last point smoothly), vertical
     (its last leg), and line (where the mouse should be to stay on that leg; a lapping bar is beside it). The bars
     that draw themselves have only points, and intro (their place in the line) while they stay */
  let bars = [], current = null, last = null, frame = 0;
  let trail = [], direction = null; // the last TURN px of the mouse, and if the last bar was vertical
  let introStart = null; // null once the mouse has drawn

  function reset() {
    bars = [];
    current = last = null;
    context.clearRect(0, 0, innerWidth, innerHeight);
  }

  function redraw() {
    if (bars.length && !frame) frame = requestAnimationFrame(draw);
  }

  /* a line of bars on each side with enough space, over almost the full height: down on the left, with one lap, and up
     on the right, with two. The last bar is bent away from the text where there is room for it */
  function addIntro() {
    if (introStart === null || !allowed.matches) return;
    const columns = keptFree().filter(r => r.height >= innerHeight);
    const left = Math.min(...columns.map(r => r.x)), right = Math.max(...columns.map(r => r.x + r.width));
    const add = (from, to, start, end, laps) => {
      const space = Math.abs(to - from), away = Math.sign(to - from), down = Math.sign(end - start);
      if (space < 2.5 * WIDTH) return;
      const leg = space > 8 * WIDTH ? Math.min(0.3 * space, 110) : 0, x = (from + to - away * (leg + BESIDE)) / 2;
      const size = (Math.abs(end - start) * innerHeight + laps * LAP) / (laps + 1); // of each bar
      for (let i = 0; i <= laps; i++) {
        const y = start * innerHeight + down * i * (size - LAP), line = x + (i % 2) * away * BESIDE;
        const points = [{x: line, y}, {x: line, y: y + down * size}];
        if (i === laps && leg) points.push({x: line + away * leg, y: y + down * size});
        bars.push({points, intro: {part: i, parts: laps + 1}});
      }
    };
    add(left, 0, 0.06, 0.92, 1);
    add(right, innerWidth, 0.94, 0.08, 2);
    redraw();
  }

  function endIntro() {
    if (introStart === null) return;
    introStart = null;
    for (const bar of bars) {
      if (bar.intro) Object.assign(bar, {intro: false, time: performance.now() - HOLD}); // fades at once
    }
  }

  // the first part of a bar, as long as the given share of it
  function firstPart(points, share) {
    let rest = share * points.slice(1).reduce((sum, p, i) => sum + distance(points[i], p), 0);
    const part = [points[0]];
    for (let i = 1; i < points.length && rest > 0; i++) {
      const a = points[i - 1], b = points[i], size = distance(a, b), u = Math.min(1, rest / size);
      part.push({x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u});
      rest -= size;
    }
    return part;
  }

  function resize() {
    const ratio = devicePixelRatio || 1;
    canvas.width = innerWidth * ratio;
    canvas.height = innerHeight * ratio;
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    reset();
    addIntro();
  }

  function keptFree() {
    const boxes = selector => [...document.querySelectorAll(selector)].map(e => e.getBoundingClientRect())
      .filter(r => r.width && r.height);
    return [
      ...boxes(COLUMNS).map(r => ({x: r.x - MARGIN, y: 0, width: r.width + 2 * MARGIN, height: innerHeight})),
      ...boxes(BARS),
    ];
  }

  const distance = (a, b) => Math.hypot(b.x - a.x, b.y - a.y);

  function addBar(from, vertical, line, side) {
    current = {points: [from, {...from}], tip: {...from}, vertical, line, side, time: 0};
    bars.push(current);
  }

  // the end of the bar moves to the mouse, along the last leg
  function follow(mouse) {
    const axis = current.vertical ? 'y' : 'x';
    current.points.at(-1)[axis] = mouse[axis];
    current.time = performance.now();
  }

  function bend(mouse) {
    const {points, vertical} = current, from = points.at(-1);
    points.push({...from});
    current.tip = {...from};
    current.vertical = !vertical;
    current.line = vertical ? from.y : from.x;
    follow(mouse);
  }

  function remember(mouse) {
    trail.push(mouse);
    let length = 0, i = trail.length - 1;
    while (i > 0 && length < TURN) length += distance(trail[i - 1], trail[i--]);
    trail = trail.slice(i);
  }

  // if the mouse goes vertically (or else horizontally), which has to be clear to change the direction of the bars
  function goesVertically(before) {
    const x = Math.abs(trail.at(-1).x - trail[0].x), y = Math.abs(trail.at(-1).y - trail[0].y);
    if (before === null) return y > x;
    return before ? x < CLEAR * y : y > CLEAR * x;
  }

  // the next bar, beside the end of this one
  function lap(mouse) {
    const {points, vertical, line, side} = current, [start, end] = points.slice(-2);
    const along = vertical ? 'y' : 'x', across = vertical ? 'x' : 'y', from = {...end};
    from[along] -= Math.sign(end[along] - start[along]) * LAP;
    from[across] = end[across] + (side ? -side : 1) * BESIDE;
    addBar(from, vertical, line, side ? -side : 1);
    follow(mouse);
  }

  // a leg too short for a bend after it goes the other way instead: from the start of the bar, or as the leg before it
  function turnLeg(mouse) {
    const {points, vertical} = current;
    if (points.length > 2) points.pop();
    else points[1] = {...points[0]};
    const from = points.at(-1);
    current.tip = {...from};
    current.vertical = !vertical;
    current.line = vertical ? from.y : from.x;
    follow(mouse);
  }

  // the bar follows the mouse, bends, or is lapped by the next one
  function carryOn(mouse) {
    const {points, vertical, line} = current, leg = () => distance(...points.slice(-2));
    const turned = Math.abs((vertical ? mouse.x : mouse.y) - line) > LIMIT && goesVertically(vertical) !== vertical;
    if (turned && leg() < MIN_LEG) {
      turnLeg(mouse);
    } else if (turned) {
      if (points.length - 2 === MAX_BENDS) lap(points.at(-1));
      bend(mouse);
    } else {
      follow(mouse);
      const length = points.slice(1).reduce((sum, p, i) => sum + distance(points[i], p), 0);
      if (length > MAX_LENGTH && leg() > 1.5 * LAP) lap(mouse);
    }
  }

  function move(event) {
    if (!allowed.matches || event.pointerType !== 'mouse') return;
    const mouse = {x: event.clientX, y: event.clientY};
    if (keptFree().some(r => mouse.x > r.x && mouse.x < r.x + r.width && mouse.y > r.y && mouse.y < r.y + r.height)) {
      current = last = direction = null;
      trail = [];
      return;
    }
    remember(mouse);
    if (current) {
      carryOn(mouse);
      last = mouse;
    } else if (!last) {
      last = mouse;
    } else if (distance(last, mouse) >= START) {
      endIntro();
      const vertical = direction = goesVertically(direction);
      addBar(last, vertical, vertical ? last.x : last.y, 0);
      follow(mouse);
      last = mouse;
    }
    redraw();
  }

  // the axis of a bar with rounded corners: its length, and the point at a distance along and across it
  function axisOf(points) {
    const parts = [];
    let from = points[0], length = 0;
    const add = (size, at) => { if (size > 0) parts.push({start: length, size, at}); length += Math.max(size, 0); };
    const straight = to => {
      const a = from, size = distance(a, to), ux = (to.x - a.x) / size, uy = (to.y - a.y) / size;
      add(size, (s, t) => [a.x + ux * s - uy * t, a.y + uy * s + ux * t]);
    };
    for (let i = 1; i < points.length - 1; i++) {
      const [a, b, c] = points.slice(i - 1, i + 2), before = distance(a, b), after = distance(b, c);
      if (!before || !after) continue;
      const r = Math.min(RADIUS, i > 1 ? before / 2 : before, i < points.length - 2 ? after / 2 : after);
      const ux = (b.x - a.x) / before, uy = (b.y - a.y) / before, vx = (c.x - b.x) / after, vy = (c.y - b.y) / after;
      const turn = Math.sign(ux * vy - uy * vx);
      if (!turn) continue;
      straight({x: b.x - ux * r, y: b.y - uy * r});
      const center = {x: b.x - ux * r + vx * r, y: b.y - uy * r + vy * r};
      add(r * Math.PI / 2, (s, t) => {
        const angle = s / r, q = r - turn * t; // from the center: -v at the start of the bend, u at its end
        return [center.x + q * (ux * Math.sin(angle) - vx * Math.cos(angle)),
          center.y + q * (uy * Math.sin(angle) - vy * Math.cos(angle))];
      });
      from = {x: b.x + vx * r, y: b.y + vy * r};
    }
    straight(points.at(-1));
    return {length, at: (s, t) => {
      const part = parts.findLast(p => s >= p.start) || parts[0];
      return part.at(s - part.start, t);
    }};
  }

  function outline(points) {
    const {length, at} = axisOf(points), path = new Path2D(), w = WIDTH;
    if (length < w / 2) return path;
    const polygon = corners => {
      corners.forEach(([s, t], i) => path[i ? 'lineTo' : 'moveTo'](...at(s, t * w)));
      path.closePath();
    };
    const along = (t, end) => { // an edge, following the bends
      const edge = [];
      for (let s = 0; s < end; s += 1.5) edge.push([s, t(s)]);
      return [...edge, [end, t(end)]];
    };
    const rib = (s, place) => s < length - w * END && Math.abs((s / w) % PITCH - place) < RIB_HALF ? RIB : 0;
    const oval = (s, depth) => [-0.5, -0.4, -0.25, 0, 0.25, 0.4, 0.5]
      .map(t => [s + depth * w * Math.sqrt(1 - 4 * t * t), t]);
    polygon([...along(s => -0.5 - rib(s, LEFT_RIB), length), ...oval(length, END),
      ...along(s => 0.5 + rib(s, RIGHT_RIB), length).reverse()]);
    polygon([...oval(length, -END), ...oval(length, -END - 0.06).reverse()]); // the edge of the oval end
    const end = length - w * (END + 0.12);
    if (end > 0) polygon([...along(() => SLIT[0], end), ...along(() => SLIT[1], end).reverse()]);
    for (let s = 0; s + 0.7 * w < end; s += PITCH * w) {
      for (const hole of HOLES) polygon(hole.map(([a, t]) => [s + a * w, t]));
    }
    return path;
  }

  function draw() {
    const now = performance.now();
    const intro = introStart === null ? 1 : Math.min(1, Math.max(0, (now - introStart - INTRO_DELAY) / INTRO));
    const eased = intro * intro * (3 - 2 * intro); // slow at both ends
    const share = ({part, parts}) => Math.min(1, Math.max(0, eased * parts - part));
    bars = bars.filter(bar => bar.intro || now - bar.time < HOLD + FADE);
    if (!bars.includes(current)) current = null;
    context.clearRect(0, 0, innerWidth, innerHeight);
    context.fillStyle = getComputedStyle(document.body).getPropertyValue('--color-brand-primary');
    for (const bar of bars) {
      const end = bar.points.at(-1);
      if (bar.intro) {
        bar.path = outline(firstPart(bar.points, share(bar.intro))); // one after the other
      } else if (!bar.tip) {
        // one that drew itself, now fading
      } else if (!bar.path || distance(bar.tip, end) > 0.1) {
        bar.tip.x += (end.x - bar.tip.x) * 0.35;
        bar.tip.y += (end.y - bar.tip.y) * 0.35;
        bar.path = outline([...bar.points.slice(0, -1), bar.tip]);
      }
      const fading = bar.intro ? 1 : Math.min(1, 1 - (now - bar.time - HOLD) / FADE);
      context.globalAlpha = (bar.tip ? OPACITY : INTRO_OPACITY) * fading;
      context.fill(bar.path, 'evenodd');
    }
    for (const r of keptFree()) { // whole pixels, so no faint edge is left
      const x = Math.floor(r.x), y = Math.floor(r.y);
      context.clearRect(x, y, Math.ceil(r.x + r.width) - x, Math.ceil(r.y + r.height) - y);
    }
    // nothing moves once the bars that draw themselves are complete
    frame = bars.some(bar => !bar.intro) || (bars.length && intro < 1) ? requestAnimationFrame(draw) : 0;
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.body.append(canvas);
    introStart = performance.now();
    resize();
    addEventListener('resize', resize);
    allowed.addEventListener('change', resize);
    addEventListener('pointermove', move, {passive: true});
    // the color of the bars that stay, after a change to light or dark
    new MutationObserver(redraw).observe(document.body, {attributeFilter: ['data-theme']});
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', redraw);
    document.documentElement.addEventListener('pointerleave', () => { current = last = direction = null; trail = []; });
  });
})();

// Hero scene, in the house style of Joshua Tree, Keyrate and Plank. Loose tiles carrying the game's own sprites
// drift at three depths around the title, and the steward's report for each year types out under the buttons.
// Every layer eases toward the scroll position at its own speed and leans away from the pointer.
// Reduced motion gets a still scene.
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const YEARS = [
  'Bought 40 acres. Fed 2,000 bushels.',
  'A fine harvest, 5 bushels an acre.',
  'Rats ate 214 bushels from the barn.',
  '12 people came to the city.',
  'Plague. Half the people are gone.',
  'Nobody starved this year.',
  'Sold 30 acres at 24 bushels each.',
  'The river flooded the low fields.',
  'A trader paid in grain and sheep.',
  'Ten years. History gives you an A+.',
];

let atlas = {}, sheet = [512, 0];
const spr = (name, px) => {
  const s = el('span', 'spr'), f = atlas[name];
  if (!f) return s;
  const [x, y, w, h] = f, k = px / Math.max(w, h);
  s.style.cssText = `width:${w * k}px;height:${h * k}px;background-size:${sheet[0] * k}px ${sheet[1] * k}px;background-position:-${x * k}px -${y * k}px`;
  return s;
};

const hero = document.querySelector('.hero'), sky = document.getElementById('hsky');
const layers = [];

fetch('play/sprites.json').then((r) => r.json()).then((a) => { atlas = a; sheet[1] = Math.max(...Object.values(a).map(([, y, , h]) => y + h)); if (sky) tiles(); }).catch(() => {});
if (!still) report();

// One line of the report per year. Paused while the page is hidden or scrolled away.
let onscreen = true;
if ('IntersectionObserver' in window && hero) new IntersectionObserver(([e]) => { onscreen = e.isIntersecting; }).observe(hero);
const awake = async () => { while (document.hidden || !onscreen) await wait(400); };

async function report() {
  const line = document.getElementById('dLine'), yr = document.getElementById('dYear');
  await wait(600);
  for (let n = 0; ; n++) {
    if (yr) yr.textContent = `Year ${(n % 10) + 1}`;
    const text = YEARS[n % YEARS.length];
    for (let i = 0; i <= text.length; i++) { await awake(); if (line) line.textContent = text.slice(0, i); await wait(38 + Math.random() * 46); }
    await wait(2400);
    for (let i = text.length; i >= 0; i -= 2) { await awake(); if (line) line.textContent = text.slice(0, i); await wait(14); }
    await wait(300);
  }
}

// Loose tiles at three depths; the middle stays clear for the title.
function tiles() {
  let seed = 11;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const few = innerWidth < 600;
  const things = ['wheat_2_0', 'sack', 'house_a', 'rat_0', 'king_0', 'sun_0', 'sheep_0', 'camel_0', 'granary', 'ox_0', 'palm_0', 'ghost', 'cat_0', 'boat', 'flag_0', 'tombstone', 'fish', 'villager_c_0'];
  const depths = [
    { cls: 'far', n: 12, size: 26, lag: .7, o: .5, tilt: 10, spin: .02 },
    { cls: 'mid', n: 9, size: 44, lag: .35, o: .75, tilt: 20, spin: .05 },
    { cls: 'near', n: 6, size: 76, lag: -.35, o: .96, tilt: 36, spin: .1 },
  ];
  for (const d of depths) {
    const layer = sky.appendChild(el('div', 'layer ' + d.cls));
    const n = few ? (d.cls === 'near' ? 0 : Math.ceil(d.n / 2)) : d.n;
    for (let i = 0; i < n; i++) {
      const side = i % 2, slot = Math.floor(i / 2), slots = Math.ceil(n / 2);
      const band = d.cls === 'far' ? 24 : 10;
      const x = side ? 98 - band + rnd() * band - 4 : 2 + rnd() * band;
      const y = 4 + (slot + .15 + rnd() * .7) * (74 / slots);
      const t = layer.appendChild(el('span', 'tile' + (d.cls !== 'far' && rnd() < .22 ? ' ring' : '')));
      t.appendChild(spr(things[(i * 7 + layers.length * 5 + 2) % things.length], d.size * .58));
      t.style.cssText = `left:${x.toFixed(1)}%;top:${y.toFixed(1)}%;--s:${d.size}px;opacity:${d.o};` +
        `animation-duration:${(5 + rnd() * 5).toFixed(1)}s;animation-delay:${(-rnd() * 10).toFixed(1)}s;--r:${Math.round(rnd() * 40 - 20)}deg`;
      t.dataset.spin = ((rnd() < .5 ? -1 : 1) * d.spin * (.6 + rnd() * .8)).toFixed(3);
    }
    layers.push({ layer, lag: d.lag, tilt: d.tilt, tiles: [...layer.children] });
  }
}

// Parallax, eased toward the target each frame so a flick of the wheel glides.
if (!still && hero) {
  const now = { y: scrollY, px: 0, py: 0 }, goal = { y: scrollY, px: 0, py: 0 };
  let running = false;
  const frame = () => {
    let moving = false;
    for (const k in now) {
      const d = goal[k] - now[k];
      now[k] = Math.abs(d) < .05 ? goal[k] : now[k] + d * .12;
      if (now[k] !== goal[k]) moving = true;
    }
    const y = now.y;
    if (y < innerHeight * 1.4) {
      for (const { layer, lag, tilt, tiles } of layers) {
        layer.style.transform = `translate3d(${(now.px * tilt).toFixed(2)}px,${(y * lag + now.py * tilt * .6).toFixed(2)}px,0)`;
        for (const t of tiles) t.style.rotate = `${(y * t.dataset.spin).toFixed(2)}deg`;
      }
    }
    running = moving;
    if (moving) requestAnimationFrame(frame);
  };
  const kick = () => { if (!running) { running = true; requestAnimationFrame(frame); } };
  addEventListener('scroll', () => { goal.y = scrollY; kick(); }, { passive: true });
  if (matchMedia('(pointer: fine)').matches) addEventListener('pointermove', (e) => {
    goal.px = -(e.clientX / innerWidth - .5); goal.py = -(e.clientY / innerHeight - .5); kick();
  }, { passive: true });
}

// Hero scene, in the house style of Joshua Tree, Keyrate and Plank. The acres under the title live through a year
// while the steward's report types out below the buttons: the fields are sown, grow, ripen, rats get into a few,
// then the harvest clears them. Loose tiles carrying the game's own sprites drift at three depths. Every layer eases
// toward the scroll position at its own speed and leans away from the pointer. Reduced motion gets a still scene.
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

let atlas = {};
const spr = (name, px) => {
  const s = el('span', 'spr'), f = atlas[name];
  if (!f) return s;
  const [x, y, w, h] = f, k = Math.max(1, px / Math.max(w, h));
  s.style.cssText = `width:${w * k}px;height:${h * k}px;background-size:${256 * k}px ${150 * k}px;background-position:-${x * k}px -${y * k}px`;
  return s;
};

const hero = document.querySelector('.hero');
const fields = document.getElementById('hfields'), sky = document.getElementById('hsky');
const acres = [], layers = [];

fetch('play/sprites.json').then((r) => r.json()).then((a) => { atlas = a; build(); }).catch(() => {});

function build() {
  const f = parseFloat(getComputedStyle(hero).getPropertyValue('--f')) || 60;
  if (fields) {
    const plots = fields.appendChild(el('div', 'plots'));
    let seed = 3;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 44; i++) {
      const a = plots.appendChild(el('div', 'acre'));
      const house = rnd() < .14;
      const s = a.appendChild(spr(house ? ['house_a', 'house_b', 'house_c'][i % 3] : 'wheat_2_0', f * (house ? .62 : .56)));
      acres.push({ a, s, house, wheat: house ? null : s });
      if (!house) { s.classList.toggle('off', !still); if (still) a.classList.add('sown', 'ripe'); }
    }
    if (!still) queueMicrotask(year);
  }
  if (sky) tiles();
}

// One year per line: sow, grow, ripen, rats, harvest. Paused while the page is hidden or scrolled away.
let onscreen = true;
if ('IntersectionObserver' in window && hero) new IntersectionObserver(([e]) => { onscreen = e.isIntersecting; }).observe(hero);
const awake = async () => { while (document.hidden || !onscreen) await wait(400); };

async function year() {
  const line = document.getElementById('dLine'), yr = document.getElementById('dYear');
  const fieldsOnly = acres.filter((x) => x.wheat);
  const stage = (n) => { for (const x of fieldsOnly) { const st = Math.min(n, 2); x.s.replaceWith(x.s = spr(`wheat_${st}_0`, x.s.offsetHeight || 40)); x.wheat = x.s; } };
  await wait(600);
  for (let n = 0; ; n++) {
    await awake();
    if (yr) yr.textContent = `Year ${(n % 10) + 1}`;
    const text = YEARS[n % YEARS.length];
    // sow while the line starts
    fieldsOnly.forEach((x, i) => setTimeout(() => { x.a.classList.add('sown'); x.s.classList.remove('off'); }, i * 18));
    stage(0);
    for (let i = 0; i <= text.length; i++) {
      await awake();
      if (line) line.textContent = text.slice(0, i);
      if (i === Math.floor(text.length / 3)) stage(1);
      if (i === Math.floor((text.length * 2) / 3)) { stage(2); fieldsOnly.forEach((x) => x.a.classList.add('ripe')); }
      await wait(38 + Math.random() * 46);
    }
    // rats get into a few fields
    const hit = fieldsOnly.filter(() => Math.random() < .12);
    for (const x of hit) { x.a.classList.add('rats'); const r = spr('rat_0', (x.s.offsetHeight || 40) * .9); r.classList.add('rat'); x.a.appendChild(r); x.rat = r; }
    await wait(700);
    for (const x of hit) { x.a.classList.remove('rats'); x.rat?.remove(); x.s.classList.add('off'); }
    await wait(1500);
    // harvest: the fields clear in a wave
    fieldsOnly.forEach((x, i) => setTimeout(() => { x.s.classList.add('off'); x.a.classList.remove('sown', 'ripe'); }, i * 14));
    await wait(900);
    if (line) line.textContent = '';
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
      if (fields) fields.style.transform = `translate3d(${(now.px * 8).toFixed(2)}px,${(y * .5 + now.py * 5).toFixed(2)}px,0)`;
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

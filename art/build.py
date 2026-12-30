"""Draws every sprite and copies the story into the app and the web game. Run: python3 art/build.py
Sprites go to app/App/Sprites, and as one sheet to web/play/sprites.png. story.json goes beside them.
Two sprite pixels make one art pixel, the unit both scenes lay out in (DENSITY in Scene.swift and scene.js)."""
import json, math, os, shutil
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DARK, SHADE, WARM = (24, 21, 40), (38, 36, 78), (255, 246, 222)
C = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in dict(
    ink="23262d", white="f7f7f5", plaster="e3e5ea", stone="9aa2b1", slate="68728a", steel="b9bfc8",
    terra="b5502c", ember="dd7d52", blue="3b6fc0", sky="a6cbee", teal="2f8a86", leaf="58993b", pine="2f6b3a",
    gold="e8b02e", ochre="b98717", wood="7d5a48", bark="8a6b55", plum="7c4a78", rose="c9646a", red="d04a4a",
    camel="b07a52", ox="7a5240", fur="8a8f9c", ginger="dc8444", moss="8cb447", glow="ffd36b",
    s1="f6d3b3", s2="e2ab80", s3="c08457", s4="8f5e3c", s5="66432e", sick="a9c26a",
    black="33303c", brown="5a3b24", blond="d2a84a", auburn="9c4a26", grey="c9ccd2").items()}

def mix(a, b, k): return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
def tone(name, t):
    """Five steps of one colour. Shade leans cool and violet, light leans warm."""
    c = C[name]
    return mix(c, SHADE, min(-t * 0.26, 0.7)) if t < 0 else mix(c, WARM, min(t * 0.27, 0.7))

class Art:
    def __init__(self, w, h): self.w, self.h, self.px = w, h, {}
    def put(self, x, y, m, t=0, a=255):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h: self.px[(x, y)] = tuple(int(v) for v in tone(m, t)) + (a,)
    def wipe(self, x, y): self.px.pop((x, y), None)
    def box(self, x, y, w, h, m, t=0):
        for j in range(int(h)):
            for i in range(int(w)): self.put(x + i, y + j, m, t)
    def dots(self, pts, m, t=0):
        for x, y in pts: self.put(x, y, m, t)
    def ball(self, cx, cy, rx, ry, m, t=0, a=255, keep=None):
        """An ellipse lit as a ball from the top left."""
        for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
            for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
                nx, ny = (x - cx) / rx, (y - cy) / ry; d = nx * nx + ny * ny
                if d > 1 or (keep and not keep(x, y)): continue
                l = -0.52 * nx - 0.66 * ny + 0.54 * math.sqrt(1 - d)
                self.put(x, y, m, t + (1 if l > 0.82 else 0 if l > 0.36 else -1 if l > -0.12 else -2), a)
    def lathe(self, y0, y1, edges, m, t=0):
        """Rows between two edges, lit as if the shape were round: robes, trunks, pots, towers."""
        for y in range(int(y0), int(y1)):
            l, r = edges(y); l, r = round(l), round(r)
            for x in range(l, r + 1):
                u = (x - l) / max(r - l, 1)
                self.put(x, y, m, t + (1 if u < 0.2 else 0 if u < 0.62 else -1 if u < 0.88 else -2))
    def limb(self, x0, y0, x1, y1, r, m, t=0):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            for j in range(math.floor(y - r), math.ceil(y + r) + 1):
                for k in range(math.floor(x - r), math.ceil(x + r) + 1):
                    if (k - x) ** 2 + (j - y) ** 2 <= r * r: self.put(k, j, m, t + (0 if k <= x + r * 0.35 else -1))
    def image(self, soft=False):
        """The outline is a deep version of the colour it wraps, never flat black."""
        im = Image.new("RGBA", (self.w + 2, self.h + 2), (0, 0, 0, 0))
        for (x, y), c in self.px.items(): im.putpixel((x + 1, y + 1), c)
        if not soft:
            for (x, y), c in self.px.items():
                edge = tuple(int(v) for v in mix(c, DARK, 0.74)) + (255,)
                for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    if (x + dx, y + dy) not in self.px: im.putpixel((x + dx + 1, y + dy + 1), edge)
        return im

OUT, SOFT = {}, set()
def add(name, art, soft=False):
    OUT[name] = art
    if soft: SOFT.add(name)

# ---- people. A look is skin, hair, tunic, second colour, long robe, hat, beard, long hair, and what they carry.
LOOKS = dict(
    a=("s1", "brown", "terra", "white", False, None, True, False, None),
    b=("s4", "black", "blue", "gold", False, "wrap", False, False, "sack"),
    c=("s2", "blond", "leaf", "ochre", False, "straw", False, False, "hoe"),
    d=("s5", "black", "slate", "steel", True, "hood", False, False, "staff"),
    e=("s3", "auburn", "ember", "blue", False, "band", False, True, None),
    f=("s1", "auburn", "blue", "gold", True, None, False, True, "jar"),
    g=("s3", "black", "terra", "ink", False, "straw", True, False, None),
    h=("s5", "grey", "teal", "gold", True, None, True, False, "staff"),
    i=("s2", "black", "white", "terra", False, "wrap", True, False, None),
    j=("s4", "black", "gold", "plum", False, "bald", False, False, "sack"),
    k=("s1", "blond", "plum", "rose", True, "band", False, True, "basket"),
    l=("s2", "brown", "rose", "blue", True, "wrap", False, True, "jar"),
    sick=("sick", "black", "moss", "pine", False, None, False, False, None))

def person(look, f=0, cheer=None, ill=False):
    skin, hair, cloth, trim, robe, hat, beard, long, item = look
    s = Art(26, 40); g = 38; cx = 12
    near = (4, 1, -4, -1)[f] if cheer is None else (-3, -4)[cheer]
    far = -near
    up = 2 if cheer == 1 else 0            # the jump
    lean = 1 if ill else 0
    def leg(dx, raised, t):
        fx, fy = cx + dx, g - 1 - raised - up
        s.limb(cx + (1 if dx > 0 else -1), 28 - up, fx, fy - 1, 1.3, skin, t)
        s.box(fx - 1, fy, 4, 1, "wood", t); s.box(fx - 1, fy - 1, 3, 1, "wood", t + 1)
    leg(far, 2 if f == 3 else 0, -1)
    if cheer is None:                      # the far arm swings against the far leg
        s.limb(cx + 2 + lean, 19, cx + 2 + near * 0.9, 25, 1.2, skin, -1)
    leg(near, 2 if f == 1 else 0, 0)
    y = -up
    if long: s.lathe(12 + y, 22 + y, lambda _: (cx - 5, cx - 1), hair, -1)
    if robe:
        s.lathe(18 + y, 35 + y, lambda q: (cx - 3.6 - (q - 18 - y) * 0.13 + lean, cx + 3.6 + (q - 18 - y) * 0.13 + near * 0.05), cloth)
        s.box(cx - 5, 34 + y, 12, 1, trim)
    else:
        s.lathe(18 + y, 30 + y, lambda q: (cx - 3.6 - max(0, q - 24 - y) * 0.3 + lean, cx + 3.8 + max(0, q - 24 - y) * 0.3), cloth)
        for x in range(cx - 5, cx + 7, 2): s.put(x, 30 + y, cloth, -1)   # a fringed hem
    for i in range(8): s.box(cx - 3 + i + lean, 18 + i + y, 2, 1, trim, 0 if i < 5 else -1)   # the shawl, over one shoulder
    s.box(cx - 3, 25 + y, 8, 1, trim, -1)
    hx, hy = cx + 0.6 + lean * 2, 12.5 + y + lean * 2
    if cheer is not None:
        for d in (-1, 1): s.limb(cx + d * 4, 19 + y, cx + d * (7 if cheer == 0 else 8), (11 if cheer == 0 else 8) + y, 1.3, skin, 0 if d < 0 else -1)
    # head: hair behind, face, then hair, beard and hat on top
    s.ball(hx - 0.4, hy - 0.5, 5.2, 5.4, hair)
    s.ball(hx + 0.4, hy + 0.3, 4.6, 4.7, skin)
    fringe = lambda x, q: q < hy - 2.4 or (x < hx - 2.6 and q < hy + 2)
    if hat != "bald": s.ball(hx - 0.2, hy - 0.3, 5.0, 5.2, hair, keep=fringe)
    else: s.ball(hx, hy, 4.9, 5.0, skin, keep=lambda x, q: q < hy + 1)
    ex, ey = int(hx), int(hy)
    for x in (ex + 1, ex + 4): s.box(x, ey, 1, 2, "ink", -1)
    if cheer is not None: s.box(ex + 2, ey + 3, 2, 1, "red", -1)
    if ill: s.box(ex + 2, ey + 3, 2, 1, "pine", -1)
    if beard: s.ball(hx + 1, hy + 2.6, 4, 3.4, hair, keep=lambda x, q: q > hy + 2 and not (q == ey + 3 and ex + 2 <= x <= ex + 3))
    if hat == "straw":
        s.ball(hx, hy - 5, 3.6, 3.4, "gold"); s.box(ex - 6, ey - 3, 14, 1, "gold", 1); s.box(ex - 5, ey - 2, 12, 1, "ochre"); s.box(ex - 3, ey - 4, 7, 1, trim)
    elif hat == "wrap":
        s.ball(hx, hy - 4, 5.6, 3.4, trim); s.box(ex - 4, ey - 3, 9, 1, trim, -1); s.dots([(ex - 5, ey), (ex - 5, ey - 1), (ex - 6, ey + 1)], trim, -1); s.box(ex + 1, ey - 5, 2, 2, "red" if trim != "terra" else "gold")
    elif hat == "band": s.box(ex - 4, ey - 3, 9, 2, trim); s.box(ex - 4, ey - 2, 9, 1, trim, -1)
    elif hat == "hood":
        s.ball(hx - 0.4, hy, 6, 6.2, cloth, keep=lambda x, q: q < hy - 2 or x < hx - 2 or (x > hx + 4 and q < hy + 2)); s.lathe(17 + y, 20 + y, lambda q: (cx - 5, cx + 5), cloth, 0)
    # the near arm, and whatever is in it
    if cheer is None:
        hand = (cx - 1 - near * 0.9 + lean, 26 - abs(near) * 0.25)
        if ill: hand = (cx + 3, 23)
        elif item in ("sack", "basket", "jar"): hand = (cx - 4, 12 + (item != "basket") * 3)
        elif item in ("staff", "hoe"): hand = (cx + 6, 23)
        if item == "staff": s.box(cx + 6, 11, 1, 26, "wood", 1); s.box(cx + 7, 11, 1, 26, "wood", -1); s.ball(cx + 6.5, 10, 1.5, 1.5, "gold")
        if item == "hoe": s.box(cx + 6, 9, 1, 27, "wood", 1); s.box(cx + 7, 9, 5, 2, "steel"); s.box(cx + 10, 11, 2, 2, "steel", -1)
        if item == "sack": s.ball(cx - 6, 16, 4, 4.6, "ochre", 1); s.box(cx - 7, 11, 3, 1, "terra")
        if item == "jar": s.ball(cx - 6, 14, 3.4, 4, "terra", 0); s.box(cx - 7, 9, 3, 2, "terra", 1); s.box(cx - 8, 14, 5, 1, "white")
        if item == "basket":
            s.lathe(3, 7, lambda q: (cx - 5 + (q - 3) * 0.5, cx + 6 - (q - 3) * 0.5), "ochre"); s.dots([(cx - 3, 5), (cx, 5), (cx + 3, 5)], "ochre", -2)
            for i, m in enumerate(("red", "leaf", "gold", "red")): s.ball(cx - 3 + i * 2.4, 2.4, 1.4, 1.4, m)
        s.limb(cx - 2 + lean, 20, *hand, 1.4, skin)
        s.box(cx - 3 + lean, 18, 3, 3, cloth, 1)     # sleeve
    return s
for name, look in LOOKS.items():
    for f in range(4): add(f"villager_{name}_{f}", person(look, f, ill=name == "sick"))
    if name != "sick":
        for f in (0, 1): add(f"cheer_{name}_{f}", person(look, cheer=f))

def king(frame):
    """A long curled beard, a tall gold crown and a cape, after the palace reliefs."""
    s = Art(30, 48); cx, g = 14, 46; grief = frame == 2; d = 2 if grief else 0
    s.lathe(20, 45, lambda y: (cx - 6 - (y - 20) * 0.16, cx + 6 + (y - 20) * 0.16), "terra", -1)          # cape
    for x in (cx - 5, cx + 2): s.box(x, g - 2, 5, 2, "wood")
    s.lathe(20, 45, lambda y: (cx - 4.6 - (y - 20) * 0.06, cx + 4.8 + (y - 20) * 0.06), "blue")
    for y in range(31, 43, 4):
        for x in range(cx - 4 + (y // 4 % 2) * 2, cx + 6, 4): s.put(x, y, "gold")                           # rosettes
    s.box(cx - 6, 43, 13, 2, "gold"); s.box(cx - 6, 44, 13, 1, "ochre")
    s.box(cx - 5, 29, 11, 2, "gold"); s.box(cx - 5, 30, 11, 1, "ochre"); s.box(cx, 29, 2, 2, "red")
    hx, hy = cx + 0.5, 13 + d
    s.ball(hx, hy, 6, 6, "black"); s.ball(hx + 0.6, hy, 4.9, 5, "s2")
    if not grief:
        for x in (cx, cx + 4): s.box(x, hy - 1, 1, 2, "ink", -1); s.box(x - 1, hy - 3, 3, 1, "black")
    s.lathe(hy + 3, hy + 13, lambda y: (cx - 4 + max(0, y - hy - 8) * 0.6, cx + 6 - max(0, y - hy - 8) * 0.6), "black")
    for y in range(hy + 4, hy + 12, 2):
        for x in range(cx - 3 + (y // 2 % 2), cx + 5, 2): s.put(x, y, "black", 2)                           # curls
    s.box(cx + 1, hy + 3, 3, 1, "red", -1)
    top = hy - 13 if not grief else hy - 11
    o = 0 if not grief else -2
    s.lathe(top + 3, hy - 3, lambda y: (cx - 4 + o, cx + 6 + o), "gold"); s.box(cx - 4 + o, hy - 4, 11, 1, "ochre")
    for i in range(4): s.box(cx - 4 + o + i * 3, top + 1, 2, 2, "gold", 1)
    for i, m in enumerate(("red", "blue", "red")): s.box(cx - 2 + o + i * 3, top + 5, 2, 2, m)
    if grief:   # both hands over his face
        for k in (-1, 1): s.limb(cx + k * 5, 23, cx + 1 + k * 2, hy, 1.7, "s2", 0 if k < 0 else -1)
    else:
        s.limb(cx + 5, 22, cx + 8, 30, 1.8, "s2", -1); s.box(cx + 8, 14, 1, 31, "gold", 1); s.box(cx + 9, 14, 1, 31, "ochre"); s.ball(cx + 8.5, 13, 2.4, 2.4, "gold")
        if frame == 0: s.limb(cx - 5, 22, cx - 7, 30, 1.8, "s2")
        else: s.limb(cx - 5, 22, cx - 9, 17, 1.8, "s2"); s.limb(cx - 9, 17, cx - 9, 10, 1.6, "s2")
        s.limb(cx - 4, 21, cx - 6, 24, 2.2, "blue", 1); s.limb(cx + 5, 21, cx + 6, 24, 2.2, "blue", -1)
    return s
for f in range(3): add(f"king_{f}", king(f))

# ---- the city
def bricks(s, x, y, w, h, m, t, step=6):
    for j in range(2, h, 4):
        for i in range((j // 4 % 2) * step // 2, w - 2, step * 2): s.box(x + i, y + j, 3, 1, m, t)

def ziggurat():
    s = Art(116, 84)
    for x, y, w, h in ((0, 54, 116, 30), (14, 32, 88, 22), (28, 16, 60, 16)):
        for j in range(h):                                                   # walls lean in as they rise
            inset = round((h - j) * 0.12)
            for i in range(inset, w - inset):
                u, k = i / w, i % 10                                         # buttresses catch the light on their left edge
                s.put(x + i, y + j, "stone", (1 if k == 0 else -1 if k >= 8 else 0) + (-1 if u > 0.74 else 0) + (1 if j < 2 else 0))
        bricks(s, x + 4, y + 8, w - 8, h - 10, "stone", -2, 7)
        s.box(x + 3, y + 3, w - 6, 3, "blue"); s.box(x + 3, y + 5, w - 6, 1, "blue", -1)                    # a glazed band
        for i in range(x + 6, x + w - 6, 6): s.put(i, y + 4, "gold")
        for i in range(x + 2, x + w - 4, 6): s.box(i, y - 2, 3, 2, "stone", 1 if i < x + w * 0.74 else 0)   # battlements
        s.box(x, y + h - 1, w, 1, "stone", -2)
        for i, n in ((8, 9), (11, 6), (15, 11), (w - 20, 10), (w - 16, 6), (w - 11, 12)):                  # hanging gardens
            for j in range(min(n, h - 4)): s.put(x + i + (j // 3) % 2, y + j, "leaf", 1 if j % 3 == 0 else -1 if j % 2 else 0)
            s.ball(x + i, y - 1, 3, 2, "leaf")
    for y in range(16, 84):                                                  # the great stair, wider at the bottom
        w = 7 + (y - 16) * 0.05
        for x in range(round(58 - w), round(58 + w) + 1): s.put(x, y, "terra", (1 if y % 3 == 0 else -1 if y % 3 == 2 else 0) - (1 if x > 61 else 0))
        for x in (58 - w - 1, 58 - w - 2): s.put(round(x), y, "plaster")
        for x in (58 + w + 1, 58 + w + 2): s.put(round(x), y, "plaster", -1)
    s.box(56, 3, 28, 14, "plaster"); s.box(77, 3, 7, 14, "plaster", -1)      # the shrine
    s.box(54, 0, 32, 3, "terra"); s.box(54, 0, 32, 1, "terra", 1); s.box(56, 4, 28, 2, "gold"); s.box(56, 5, 28, 1, "ochre")
    s.box(66, 8, 8, 9, "ink"); s.box(67, 9, 6, 8, "glow", -1); s.box(68, 11, 4, 6, "glow")
    for x in (59, 78): s.box(x, 7, 3, 10, "blue"); s.box(x, 7, 1, 10, "blue", 1)
    return s
add("ziggurat", ziggurat())

def door(s, x, y, w, h, m="wood"):
    s.box(x - 1, y - 1, w + 2, h + 1, "stone", -1); s.box(x, y, w, h, m); s.box(x, y, 1, h, m, 1); s.box(x + w // 2, y, 1, h, m, -1); s.put(x + w - 2, y + h // 2, "gold")
def window(s, x, y, w=5, h=5):
    s.box(x - 1, y - 1, w + 2, h + 2, "stone", -1); s.box(x, y, w, h, "slate", -2); s.box(x, y, w, 1, "slate"); s.box(x + w // 2, y, 1, h, "wood"); s.box(x - 1, y + h + 1, w + 2, 1, "plaster", 1)
def awning(s, x, y, w, m, n=5):
    for j in range(n):
        for i in range(-j // 2, w + j // 2 + 1): s.put(x + i, y + j, m if (i // 3) % 2 == 0 else "white", (1 if j == 0 else 0) - (1 if j == n - 1 else 0))
def wall(s, x, y, w, h):
    for j in range(h):
        for i in range(w): s.put(x + i, y + j, "plaster", 1 if i < 2 else -1 if i > w * 0.76 else 0)
    s.box(x, y + h - 3, w, 3, "stone", 0); s.box(x, y + h - 1, w, 1, "stone", -1)
    s.box(x - 1, y - 1, w + 2, 2, "plaster", 1); s.box(x - 1, y + 1, w + 2, 1, "stone", -1)
    for i in range(x + 3, x + w - 2, 5): s.box(i, y + 3, 2, 2, "wood", -1)  # roof beams
    for i, j in ((w - 9, h - 10), (w - 6, h - 8), (4, 8), (7, 10)): s.box(x + i, y + j, 3, 1, "terra", 1)  # bricks showing through
def house_a():   # two floors, a red awning, a pot on the roof
    s = Art(38, 38)
    wall(s, 14, 4, 21, 16); window(s, 21, 11)
    wall(s, 2, 16, 33, 21); door(s, 7, 26, 7, 11); awning(s, 4, 20, 13, "terra"); window(s, 23, 24, 6, 5)
    s.ball(7, 13, 3, 3.4, "terra"); s.box(6, 9, 3, 1, "terra", 1); return s
def house_b():   # low and wide, washing on the roof
    s = Art(38, 34)
    for x in (4, 32): s.box(x, 3, 1, 9, "wood")
    s.box(4, 4, 29, 1, "steel")
    for x, m in ((7, "blue"), (14, "white"), (21, "ember"), (27, "gold")): s.box(x, 5, 5, 5, m); s.box(x + 4, 5, 1, 5, m, -1)
    wall(s, 2, 12, 34, 21); door(s, 24, 22, 7, 11, "teal"); awning(s, 21, 16, 13, "blue"); window(s, 6, 20, 5, 5); window(s, 14, 20, 5, 5); return s
def house_c():   # a beehive house, still built this way
    s = Art(34, 38)
    s.lathe(3, 37, lambda y: (16 - 14 * math.sqrt(1 - ((36 - y) / 34) ** 2) if y < 36 else 2, 16 + 14 * math.sqrt(1 - ((36 - y) / 34) ** 2) if y < 36 else 30), "plaster")
    for y, w in ((12, 9), (20, 12)):
        for x in range(16 - w, 16 + w, 6): s.box(x, y, 2, 2, "wood", -1)
    s.box(14, 1, 5, 3, "terra"); door(s, 12, 26, 8, 11, "leaf"); awning(s, 9, 21, 14, "leaf", 4); return s
add("house_a", house_a()); add("house_b", house_b()); add("house_c", house_c())

def granary(raised):
    """Two round towers of grain. The stone barn stands on legs so the rats cannot climb in."""
    s = Art(50, 50); d = 5 if raised else 0
    if raised:
        for x in (4, 14, 24, 34, 42): s.lathe(43, 49, lambda y, x=x: (x, x + 4), "stone"); s.box(x - 1, 42, 7, 2, "stone", 1)
    for cx, r, top, m in ((35, 11, 18, "stone" if raised else "plaster"), (16, 14, 14, "stone" if raised else "plaster")):
        s.lathe(top, 49 - d, lambda y: (cx - r, cx + r), m)
        bricks(s, cx - r + 2, top + 6, r * 2 - 4, 40 - top - d, "stone" if not raised else "slate", 0 if not raised else 1)
        s.box(cx - r, 46 - d, r * 2 + 1, 3, "stone", -1)
        for j in range(13):                                                  # thatch in steps
            w = r + 2 - (12 - j) * (r + 1) / 13
            for x in range(round(cx - w), round(cx + w) + 1):
                u = (x - cx + w) / (2 * w + 0.01); s.put(x, top - 12 + j, "terra", (1 if u < 0.3 else 0 if u < 0.65 else -1) - (1 if j % 4 == 3 else 0))
        s.ball(cx, top - 13, 1.6, 1.6, "gold")
    s.box(12, 28 - d, 9, 21, "stone", -1); s.box(13, 29 - d, 7, 20, "ink"); s.box(13, 40 - d, 7, 9, "gold"); s.box(13, 40 - d, 7, 1, "gold", 1)
    s.dots([(14, 43 - d), (17, 42 - d), (16, 46 - d), (18, 45 - d)], "ochre")
    return s
add("granary", granary(False)); add("granary_stone", granary(True))

def sack():
    s = Art(14, 14); s.ball(6.5, 8, 6, 5.4, "ochre", 1); s.lathe(1, 4, lambda y: (4, 9), "ochre", 1); s.box(4, 3, 6, 1, "terra"); s.dots([(4, 8), (6, 10), (8, 8)], "ochre", -1); return s
add("sack", sack())
def stall():     # a market stall
    s = Art(40, 34)
    for x in (3, 35): s.box(x, 8, 2, 25, "wood")
    s.box(3, 21, 34, 11, "wood"); s.box(3, 21, 34, 2, "wood", 1); s.box(3, 31, 34, 1, "wood", -2)
    for i, m in enumerate(("red", "leaf", "gold", "ember", "red", "plum")):
        for k in (0, 2.6): s.ball(7 + i * 5 + k * 0.7, 20 - (k > 0), 1.7, 1.7, m)
    awning(s, 1, 3, 37, "gold", 8); return s
add("stall", stall())

def palm(sway):
    s = Art(44, 56); tx, ty = 24 + sway, 17
    for y in range(17, 55):
        k = (y - 17) / 38; x = tx - 5 * math.sin(k * 1.7)
        s.lathe(y, y + 1, lambda _: (x - 1.6 - k, x + 1.6 + k), "bark", -1 if y % 4 == 0 else 0)
    def frond(a, n, t):
        for i in range(n):
            u = i / n; x = tx + math.cos(a) * i; y = ty - math.sin(a) * i + u * u * n * 0.62
            s.put(x, y, "leaf", t + 1); s.put(x, y + 1, "leaf", t)
            for j in range(1, round(5 * math.sin(min(1, u + 0.15) * math.pi)) + 1): s.put(x - (0.4 if math.cos(a) > 0 else -0.4) * j, y + j + 1, "leaf", t - (j % 2))
    for a, n, t in ((2.7, 19, -2), (0.4, 19, -2), (1.2, 17, -1), (2.0, 17, -1), (3.2, 20, 0), (-0.05, 20, -1), (2.45, 21, 0), (0.75, 21, 0)): frond(a + sway * 0.04, n, t)
    for x, y in ((-3, 3), (0, 4), (3, 3)): s.ball(tx + x, ty + y, 2, 2, "terra", -1)
    return s
add("palm_0", palm(0)); add("palm_1", palm(1))

def wheat(stage, sway, dry=False):
    """Five stalks to a tile, so a sown field reads as a crop."""
    s = Art(18, 26); leaf = "ochre" if dry else "leaf"
    for i, (x, tall) in enumerate(((2, 17), (5, 21), (8, 18), (12, 22), (15, 17))):
        n = tall if stage == 2 else round(tall * (0.62 if stage == 1 else 0.24)); dx = sway if stage else 0
        for j in range(n):
            u = j / max(n, 1); s.put(x + (dx if u > 0.55 else 0), 25 - j, "bark" if dry else "gold" if stage == 2 and u > 0.45 else leaf, -1 if j < 3 else 0)
        for j in range(3, n - 2, 5): s.put(x + (1 if j % 2 else -1), 25 - j, leaf, 1); s.put(x + (2 if j % 2 else -2), 24 - j, leaf, 0)
        if stage == 0: s.put(x - 1, 25 - n, leaf, 1); s.put(x + 1, 25 - n, leaf, 0)
        if stage == 2:
            for j in range(7):
                s.put(x + dx, 25 - n - j + 5, "gold", 1 if j > 3 else 0); s.put(x + dx + (1 if j % 2 else -1), 25 - n - j + 5, "gold" if i % 2 else "ochre", 1 if j % 2 == 0 else 0)
        if dry: s.put(x + dx + 1, 26 - n, "ochre", -1); s.put(x + dx + 2, 27 - n, "ochre", -1)
    return s
for st in range(3):
    for sw in range(2): add(f"wheat_{st}_{sw}", wheat(st, sw), True)
for sw in range(2): add(f"wheat_dry_{sw}", wheat(1, sw, True), True)
def reeds(sway):
    s = Art(20, 20)
    for i, (x, n) in enumerate(((2, 10), (5, 15), (8, 12), (11, 17), (14, 11), (17, 14))):
        for j in range(n): s.put(x + (sway if j > n * 0.6 else 0), 19 - j, "leaf" if i % 2 else "pine", 1 if j > n * 0.7 else 0)
        if i % 2: s.box(x + sway, 19 - n, 2, 4, "wood")
    return s
add("reeds_0", reeds(0), True); add("reeds_1", reeds(1), True)
def bush():
    s = Art(20, 13)
    for x, y, r in ((5, 8, 4.4), (14, 8, 4.6), (10, 6, 5.4)): s.ball(x, y, r, r * 0.9, "leaf", -1 if x == 14 else 0)
    s.dots([(6, 6), (11, 4), (14, 8), (9, 9)], "rose", 1); return s
add("bush", bush())
def flag(f):
    s = Art(16, 26); s.box(1, 0, 1, 26, "wood", 1); s.box(2, 0, 1, 26, "wood", -1); s.put(1, 0, "gold")
    for x in range(12):
        dy = round(math.sin(x * 0.55 + f * 2.2) * 1.3); n = 9 if x < 9 else 9 - (x - 8) * 2
        for y in range(n): s.put(3 + x, 2 + dy + y + (9 - n) // 2, "terra", 1 if math.cos(x * 0.55 + f * 2.2) > 0.4 else 0 if math.cos(x * 0.55 + f * 2.2) > -0.4 else -1)
    s.ball(8, 6.5 + round(math.sin(2.75 + f * 2.2)), 1.8, 1.8, "gold"); return s
add("flag_0", flag(0)); add("flag_1", flag(1))

# ---- animals. Far legs are darker and step against the near ones.
def legs(s, xs, y, n, m, foot, f, swing=2, r=1.2):
    for i, x in enumerate(xs):
        far = i % 2; d = swing * (1 if (i // 2 + far + f) % 2 else -1)
        s.limb(x, y, x + d, y + n - 1, r, m, -2 if far else 0); s.box(x + d - 1, y + n, 3, 1, foot, -1 if far else 0)
def camel(f):
    s = Art(52, 40)
    legs(s, (15, 18, 30, 33), 26, 11, "camel", "ink", f, 2.4, 1.5)
    s.limb(9, 20, 7, 28, 0.8, "camel", -1); s.box(6, 28, 2, 3, "wood")
    s.ball(22, 21, 14, 7.5, "camel"); s.ball(21, 13, 6.5, 6, "camel")
    s.limb(34, 21, 40, 17, 3.2, "camel"); s.limb(40, 17, 41, 9, 2.4, "camel"); s.ball(43, 7, 4.2, 3, "camel"); s.ball(47, 8.4, 2.6, 2, "camel"); s.box(40, 3, 2, 2, "camel", -1)
    s.box(44, 6, 2, 1, "ink", -1); s.box(47, 9, 3, 1, "wood", -1); s.dots([(46, 4), (46, 5), (45, 4)], "camel", 1)
    s.lathe(9, 24, lambda y: (16, 27), "terra"); s.box(16, 21, 12, 2, "gold"); s.box(16, 11, 12, 1, "blue")   # saddle blanket
    for x in range(16, 28, 2): s.put(x, 24, "gold")
    s.ball(16, 19, 3.6, 4.4, "ochre", 1); s.box(39, 11, 5, 1, "terra")
    return s
def ox(f):
    s = Art(42, 28)
    legs(s, (9, 12, 25, 28), 18, 8, "ox", "ink", f, 1.6, 1.8)
    s.limb(3, 9, 2, 17, 0.7, "ox", -1); s.box(1, 17, 2, 3, "ink")
    s.ball(16, 13, 13, 7, "ox"); s.ball(25, 11, 8, 7.6, "ox"); s.ball(33, 12, 5, 4.6, "ox"); s.ball(37, 14, 3, 2.8, "s1", -1)
    s.box(38, 13, 1, 1, "ink"); s.box(34, 10, 2, 2, "ink", -1); s.ball(29.5, 9, 2, 1.2, "ox", -1)
    for x0, x1, x2 in ((31, 29, 31), (35, 38, 37)): s.limb(x0, 7, x1, 4, 0.8, "white"); s.limb(x1, 4, x2, 1, 0.8, "white")
    s.ball(11, 11, 4, 3, "white", -1, keep=lambda x, y: y > 8); s.box(27, 3, 3, 14, "wood", 1)                 # patch and yoke
    return s
def sheep(f):
    s = Art(30, 21); legs(s, (9, 11, 18, 20), 13, 6, "slate", "ink", f, 0.8, 0.9)
    for x, y, r in ((8, 9, 5), (19, 9, 5), (13.5, 6.5, 5.4), (13, 11, 5.6), (6, 7, 3.4)): s.ball(x, y, r, r * 0.88, "white", 0 if y < 11 else -1)
    s.dots([(9, 6), (10, 6), (14, 9), (15, 9), (18, 6), (12, 12), (7, 10)], "steel")
    hy = 7 if f == 0 else 13
    s.ball(24, hy, 3.6, 3.2, "slate"); s.ball(20.8, hy - 1, 2, 1.2, "slate", -1); s.put(25, hy - 1, "white", 1); s.ball(22, hy - 3, 2.6, 1.8, "white"); return s
def cat(f):
    s = Art(28, 21); legs(s, (8, 10, 17, 19), 12, 7, "ginger", "white", f, 1.4, 1)
    s.limb(5, 11, 2, 7 - f, 1, "ginger"); s.limb(2, 7 - f, 3 + f, 2, 1, "ginger", -1)
    s.ball(12, 11, 8, 4, "ginger"); s.ball(21, 7, 4.4, 3.8, "ginger")
    for x in (18, 23): s.dots([(x, 2), (x, 3), (x + 1, 3), (x + 1, 2)], "ginger", -1)
    for x in (8, 11, 14): s.box(x, 7, 1, 3, "terra")
    s.dots([(21, 6), (24, 6)], "ink", -1); s.box(22, 9, 3, 1, "white"); s.put(23, 8, "rose"); return s
def rat(f):
    s = Art(24, 12); s.ball(12, 6, 6.6, 3.8, "slate"); s.ball(18, 7, 3.6, 2.8, "slate"); s.ball(16.4, 3.6, 1.8, 1.8, "rose"); s.put(19, 6, "ink", -2); s.put(22, 8, "rose")
    s.limb(6, 7, 1, 5 + f * 3, 0.6, "rose", -1)
    for x in (8 + f, 11 - f, 15 + f): s.box(x, 10, 2, 1, "rose", -1)
    return s
for f in (0, 1):
    add(f"camel_{f}", camel(f)); add(f"ox_{f}", ox(f)); add(f"sheep_{f}", sheep(f)); add(f"cat_{f}", cat(f)); add(f"rat_{f}", rat(f))
def fish():
    s = Art(17, 9); s.ball(10, 4, 5.4, 3, "blue", 1); s.ball(10, 6, 4, 1.4, "sky", 1)
    for i in range(4): s.box(1 + i, 1 + i, 1, 7 - i * 2, "blue")
    s.put(13, 3, "ink", -1); return s
add("fish", fish())
def bird(f):
    s = Art(18, 10); s.ball(9, 5, 3.6, 1.6, "ink", 1); s.put(13, 5, "gold")
    for i in range(7):
        y = 4 - round(i * 0.55) if f == 0 else 5 + round(i * 0.45)
        s.put(8 - i, y, "ink"); s.put(10 + i, y, "ink"); s.put(8 - i, y + 1, "slate"); s.put(10 + i, y + 1, "slate")
    return s
add("bird_0", bird(0), True); add("bird_1", bird(1), True)
def boat():      # bundled reeds, both ends curling up
    s = Art(56, 36)
    s.box(27, 2, 2, 24, "wood"); s.box(27, 2, 1, 24, "wood", 1)
    for y in range(4, 20):
        w = 15 + 3 * math.sin((y - 4) / 16 * math.pi)
        for x in range(round(w)): s.put(30 + x, y, "terra" if y in (9, 10, 14, 15) else "white", 1 if x < 3 else 0 if x < w * 0.7 else -1)
    s.box(29, 3, 17, 1, "wood")
    for x in range(4, 53):
        u = (x - 28) / 24; top = 24 - max(0, abs(u) - 0.45) ** 2 * 46; low = 34 - abs(u) ** 3 * 12
        for y in range(round(top), round(low)): s.put(x, y, "wood" if x % 7 == 0 else "ochre", (1 if y < top + 1 else 0 if y < low - 4 else -1))
    s.ball(17, 15, 3, 3, "s4"); s.lathe(18, 25, lambda y: (14, 20), "blue"); s.box(14, 12, 7, 2, "white"); s.limb(18, 20, 11, 22, 1, "s4"); s.limb(12, 14, 7, 32, 0.7, "wood", 1)
    s.ball(42, 22, 3, 3.4, "terra"); s.ball(48, 23, 2.6, 3, "terra", -1)
    return s
add("boat", boat())

# ---- weather, spirits and small things
def puffs(w, h, balls, m, a=255, base=None):
    s = Art(w, h)
    for x, y, r in balls: s.ball(x, y, r, r * 0.86, m, 0, a, keep=(lambda q, y2: y2 < base) if base else None)
    return s
add("cloud_a", puffs(66, 26, ((10, 18, 8), (54, 18, 9), (22, 13, 11), (43, 14, 11), (33, 11, 11), (32, 19, 12)), "sky", 215, 23), True)
add("cloud_b", puffs(46, 19, ((8, 13, 6), (37, 13, 7), (17, 9, 8), (28, 10, 8), (23, 13, 8)), "sky", 200, 16), True)
def sun(f):
    s = Art(44, 44); c = 21.5
    for y in range(44):
        for x in range(44):
            dx, dy = x - c, y - c; d = math.hypot(dx, dy); a = math.atan2(dy, dx) * 6 / math.pi + (0.5 if f else 0)
            if d <= 13: s.put(x, y, "gold" if d < 8 else "ember", 2 if math.hypot(dx + 3, dy + 3) < 4 else 1 if d < 10.5 else 0)
            elif 15 < d < 20.5 and abs((a % 1) - 0.5) < (20.5 - d) / 16: s.put(x, y, "ember", 1)
    return s
add("sun_0", sun(0), True); add("sun_1", sun(1), True)
def plague():
    s = Art(76, 36)
    for x, y, r in ((8, 25, 7), (68, 24, 7), (20, 19, 11), (56, 19, 11), (32, 14, 12), (45, 14, 12), (38, 22, 13)): s.ball(x, y, r, r * 0.85, "moss", 0, 225)
    for x in (31, 43): s.ball(x, 17, 3.4, 4, "pine", -2)                    # a face, if you look
    s.box(37, 22, 2, 2, "pine", -2)
    for x in range(31, 46, 3): s.box(x, 27, 2, 3, "pine", -2)
    for x, y in ((12, 30), (24, 33), (52, 33), (63, 31), (17, 8), (59, 7)): s.ball(x, y, 1.4, 1.4, "moss", -1)
    return s
add("plague", plague(), True)
def ghost():
    s = Art(20, 28); s.ball(9.5, 9, 7.5, 8, "sky", 1, 190)
    for y in range(9, 27):
        w = 7.5 - max(0, y - 19) * 0.6; o = math.sin(y * 0.5) * max(0, y - 14) * 0.14
        for x in range(round(9.5 - w + o), round(9.5 + w + o) + 1): s.put(x, y, "sky", 1 if x < 7 else 0, max(40, 190 - max(0, y - 14) * 13))
    for x in (6, 11): s.box(x, 8, 2, 3, "ink")
    s.box(8, 13, 3, 2, "slate"); return s
add("ghost", ghost(), True)
def tombstone():
    s = Art(16, 20); s.lathe(1, 18, lambda y: (2 + max(0, 5 - y), 13 - max(0, 5 - y)), "steel"); s.box(1, 17, 14, 2, "stone", -1)
    for y, w in ((6, 6), (9, 7), (12, 4)): s.box(5, y, w, 1, "slate")
    s.dots([(2, 16), (3, 15), (4, 16), (12, 16), (13, 15)], "leaf"); return s
add("tombstone", tombstone())
def skull():
    s = Art(16, 16); s.ball(7.5, 6.5, 7, 6.4, "white"); s.box(4, 11, 8, 4, "white", -1)
    for x in (3, 9): s.box(x, 6, 4, 4, "ink")
    s.box(7, 10, 2, 2, "ink"); s.box(6, 13, 1, 2, "ink"); s.box(9, 13, 1, 2, "ink"); return s
add("skull", skull(), True)
def grain():
    s = Art(7, 7); s.ball(3, 3, 3, 3, "gold"); s.box(3, 1, 1, 5, "ochre"); return s
add("grain", grain())
def flame(f):
    s = Art(12, 20); d = -1 if f else 1
    for y in range(12):
        w = 4.4 * math.sin(min(1, (y + 1) / 9) * 2.2) * 0.95; o = d * (11 - y) * 0.16
        for x in range(round(5.5 - w + o), round(5.5 + w + o) + 1): s.put(x, y, "ember")
        if y > 4:
            for x in range(round(5.5 - w * 0.5 + o), round(5.5 + w * 0.5 + o) + 1): s.put(x, y, "glow", 1 if y > 8 else 0)
    s.lathe(12, 14, lambda y: (2, 9), "gold"); s.box(5, 14, 2, 6, "wood"); return s
add("flame_0", flame(0), True); add("flame_1", flame(1), True)
def scuffle(f):
    s = Art(34, 24)
    for x, y, r in (((8, 13, 6), (25, 12, 6), (16, 9, 7), (17, 15, 7)) if f == 0 else ((9, 11, 6), (24, 14, 6), (17, 8, 6), (15, 15, 7))): s.ball(x, y, r, r * 0.85, "steel", 1)
    for x, y, m in (((3, 5, "s2"), (30, 6, "s4"), (28, 19, "wood"), (4, 19, "terra")) if f == 0 else ((30, 18, "s2"), (4, 17, "s4"), (6, 4, "wood"), (27, 4, "blue"))): s.ball(x, y, 2.4, 2.2, m)
    for x, y in (((12, 2), (22, 3), (31, 13)) if f == 0 else ((15, 1), (32, 9), (1, 11))): s.dots([(x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], "gold", 1)
    return s
add("scuffle_0", scuffle(0)); add("scuffle_1", scuffle(1))

def icon():
    """The app icon as a 64x64 grid: night sky, golden sun, the ziggurat, wheat. One source for every size."""
    px = {}
    def box(x, y, w, h, c):
        for j in range(h):
            for i in range(w): px[(x + i, y + j)] = c
    for y in range(64):
        k = y / 63
        for x in range(64): px[(x, y)] = (int(13 + 20 * k), int(18 + 26 * k), int(32 + 44 * k))
    for i in range(22):  # stars
        x, y = (i * 37 + 11) % 64, (i * 23 + 5) % 30
        px[(x, y)] = (200, 210, 230) if i % 3 else (255, 255, 255)
    for y in range(64):  # the sun and its glow
        for x in range(64):
            d = ((x - 31.5) ** 2 + (y - 27.5) ** 2) ** 0.5
            if d <= 15: px[(x, y)] = (247, 208, 104) if d <= 11 and x + y < 62 else (232, 176, 46)
            elif d <= 27:
                a = (1 - (d - 15) / 12) ** 2 * 0.55; r, g, b = px[(x, y)]
                px[(x, y)] = (int(r + (232 - r) * a), int(g + (150 - g) * a), int(b + (60 - b) * a))
    lit, face, shade, deep = (221, 125, 82), (181, 80, 44), (138, 58, 31), (96, 40, 22)
    for x, y, w, h in ((7, 44, 50, 10), (14, 34, 36, 10), (21, 24, 22, 10)):
        box(x, y, w, h, face); box(x, y, w, 2, lit); box(x + w - 7, y + 2, 7, h - 2, shade); box(x, y + h - 1, w, 1, deep)
        for bx in range(x + 3, x + w - 8, 6): box(bx, y + 4, 2, 2, shade)
    for i, y in enumerate(range(24, 54)): box(29, y, 6, 1, (245, 190, 150) if i % 2 == 0 else lit)
    box(26, 14, 12, 2, lit); box(27, 16, 10, 8, face); box(34, 16, 3, 8, shade); box(30, 18, 4, 6, (255, 211, 107)); box(31, 19, 2, 5, (255, 240, 190))
    box(0, 54, 64, 10, (9, 13, 20)); box(0, 54, 64, 1, (30, 42, 62))
    for i, x in enumerate(range(2, 63, 4)):
        hgt = 5 + (i * 7) % 3
        box(x, 62 - hgt, 1, hgt + 2, (150, 110, 24)); box(x - 1, 61 - hgt, 3, 2, (232, 176, 46)); px[(x, 60 - hgt)] = (247, 208, 104)
    return px

def write_icon():
    px = icon()
    rows = []
    for y in range(64):  # runs of one colour become one rect each
        x = 0
        while x < 64:
            c = px[(x, y)]; n = 1
            while x + n < 64 and px[(x + n, y)] == c: n += 1
            rows.append(f'<rect x="{x}" y="{y}" width="{n}" height="1" fill="#{c[0]:02x}{c[1]:02x}{c[2]:02x}"/>')
            x += n
    with open(os.path.join(ROOT, "icon.svg"), "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 64 64" shape-rendering="crispEdges">'
                '<clipPath id="r"><rect width="64" height="64" rx="13"/></clipPath><g clip-path="url(#r)">' + "".join(rows) + "</g></svg>\n")
    im = Image.new("RGB", (64, 64))
    for (x, y), c in px.items(): im.putpixel((x, y), c)
    im.resize((1024, 1024), Image.NEAREST).save(os.path.join(ROOT, "web/icon.png"))
    im.resize((192, 192), Image.NEAREST).save(os.path.join(ROOT, "web/icon-192.png"))  # home screen icon for the web game
    # Icon Composer bundle for the app: the same picture split into layers, so the system can light each one.
    # Xcode builds every icon size from it.
    layers = {"Sun": lambda x, y: y < 54 and not zig(x, y) and px[(x, y)] != sky(y),
              "Ziggurat": lambda x, y: y < 54 and zig(x, y), "Wheat": lambda x, y: y >= 54}
    def sky(y): k = y / 63; return (int(13 + 20 * k), int(18 + 26 * k), int(32 + 44 * k))
    def zig(x, y): return any(a <= x < a + w and b <= y < b + h for a, b, w, h in ((7, 44, 50, 10), (14, 34, 36, 10), (21, 24, 22, 10), (26, 14, 12, 10)))
    bundle = os.path.join(ROOT, "app/Hamurapi.icon"); shutil.rmtree(bundle, ignore_errors=True); os.makedirs(os.path.join(bundle, "Assets"))
    for name, keep in layers.items():
        layer = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        for (x, y), c in px.items():
            if keep(x, y): layer.putpixel((x, y), c + (255,))
        layer.resize((1024, 1024), Image.NEAREST).save(os.path.join(bundle, "Assets", name.lower() + ".png"))
    group = lambda name, glass, shadow: {"layers": [{"glass": glass, "image-name": name.lower() + ".png", "name": name}], "lighting": "individual",
                                         "name": name, "shadow": {"kind": "neutral", "opacity": shadow}, "specular": glass}
    with open(os.path.join(bundle, "icon.json"), "w") as f:
        json.dump({"fill": {"linear-gradient": ["extended-srgb:0.051,0.071,0.125,1.0", "extended-srgb:0.129,0.173,0.298,1.0"],
                            "orientation": {"start": {"x": 0.5, "y": 0}, "stop": {"x": 0.5, "y": 1}}},
                   "groups": [group("Wheat", False, 0.4), group("Ziggurat", True, 0.5), group("Sun", False, 0.0)],
                   "supported-platforms": {"squares": "shared"}}, f, indent=2)

if __name__ == "__main__":
    images = {name: sp.image(name in SOFT) for name, sp in OUT.items()}
    app = os.path.join(ROOT, "app/App/Sprites")
    shutil.rmtree(app, ignore_errors=True); os.makedirs(app)
    for name, im in images.items(): im.save(os.path.join(app, name + ".png"))
    # The web game gets one sheet and a map of where each sprite sits: one request, all or nothing.
    x = y = rowh = 0; where = {}
    for name, im in images.items():
        if x + im.width > 512: x, y, rowh = 0, y + rowh + 1, 0
        where[name] = [x, y, im.width, im.height]; x += im.width + 1; rowh = max(rowh, im.height)
    atlas = Image.new("RGBA", (512, y + rowh), (0, 0, 0, 0))
    for name, im in images.items(): atlas.paste(im, tuple(where[name][:2]))
    atlas.save(os.path.join(ROOT, "web/play/sprites.png"))
    for d in ("app/App", "web/play"): shutil.copy(os.path.join(ROOT, "art/story.json"), os.path.join(ROOT, d, "story.json"))
    with open(os.path.join(ROOT, "web/play/sprites.json"), "w") as f: json.dump(where, f)
    big = atlas.resize((atlas.width * 2, atlas.height * 2), Image.NEAREST)  # contact sheet for eyeballing
    sheet = Image.new("RGBA", big.size, (246, 246, 244, 255)); sheet.alpha_composite(big)
    sheet.save(os.path.join(ROOT, "art/sheet.png"))
    write_icon()
    print(len(OUT), "sprites, icon written")

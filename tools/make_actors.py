"""Builds every character of the mod: Blockbench (.bbmodel) sources, the textures and the
compact model + animation JSON the game loads. All shapes and paint are our own.

Author space: y up, feet at 0, facing -z, +x is the character's right hand. One unit is
1/32 of a block (the game draws the models at half size), and textures have two texels
per unit, so there is room for faces, buttons and stitching.
"""
import base64, io, json, math, os, random, uuid
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'src/main/resources/assets/extravillager')
TW = TH = 256      # declared texture size
S = 2              # texels per unit


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


class Model:
    def __init__(self, name, tw=TW, s=S):
        self.name = name
        self.tw, self.s = tw, s
        self.bones = []            # dicts, parents first
        self.index = {}
        self.img = Image.new('RGBA', (tw * s, tw * s))
        self.glow = Image.new('RGBA', (tw * s, tw * s))
        self.shelf_x = self.shelf_y = self.shelf_h = 0
        self.rng = random.Random(name)
        self.glows = False

    def bone(self, name, parent, pivot):
        self.index[name] = len(self.bones)
        self.bones.append(dict(name=name, parent=self.index[parent] if parent else -1,
                               pivot=pivot, boxes=[]))

    def _pack(self, w, h):
        if self.shelf_x + w > self.tw:
            self.shelf_x, self.shelf_y, self.shelf_h = 0, self.shelf_y + self.shelf_h, 0
        at = (self.shelf_x, self.shelf_y)
        self.shelf_x += w
        self.shelf_h = max(self.shelf_h, h)
        assert self.shelf_y + h <= self.tw, self.name + ' texture is full'
        return at

    def box(self, bone, x, y, z, dx, dy, dz, colour, front=None, back=None, side=None, top=None,
            glow=False, noise=0.07, inflate=0.0):
        """a cuboid with its low corner at x,y,z; the callbacks paint details on a face"""
        u, v = self._pack(2 * (dx + dz), dz + dy)
        faces = {'top': (u + dz, v, dx, dz), 'bottom': (u + dz + dx, v, dx, dz),
                 'left': (u, v + dz, dz, dy), 'front': (u + dz, v + dz, dx, dy),
                 'right': (u + dz + dx, v + dz, dz, dy), 'back': (u + 2 * dz + dx, v + dz, dx, dy)}
        details = {'front': front, 'back': back, 'left': side, 'right': side, 'top': top}
        tint = {'top': 1.14, 'bottom': 0.62, 'left': 0.86, 'front': 1.0, 'right': 0.86, 'back': 0.9}
        for face, (fx, fy, w, h) in faces.items():
            tile = Image.new('RGBA', (w * self.s, h * self.s))
            px = tile.load()
            upright = face not in ('top', 'bottom')
            for j in range(h * self.s):
                for i in range(w * self.s):
                    f = tint[face] * (1 + self.rng.uniform(-noise, noise))
                    if upright:
                        f *= 1.06 - 0.16 * j / max(1, h * self.s - 1)
                    if i == 0 or j == 0 or i == w * self.s - 1 or j == h * self.s - 1:
                        f *= 0.87
                    px[i, j] = shade(colour, f)
            if details.get(face):
                details[face](ImageDraw.Draw(tile), w * self.s, h * self.s)
            self.img.paste(tile, (fx * self.s, fy * self.s))
            if glow:
                self.glow.paste(tile, (fx * self.s, fy * self.s))
                self.glows = True
        self.bones[self.index[bone]]['boxes'].append(
            dict(at=(x, y, z), size=(dx, dy, dz), uv=(u, v), inflate=inflate))

    def sheet(self, bone, x, y, z, dx, dz, paint):
        """a flat thing seen from above; whatever the painter leaves clear stays clear"""
        u, v = self._pack(2 * (dx + dz), dz)
        tile = Image.new('RGBA', (dx * self.s, dz * self.s))
        paint(ImageDraw.Draw(tile), *tile.size)
        self.img.paste(tile, ((u + dz) * self.s, v * self.s))
        self.bones[self.index[bone]]['boxes'].append(dict(at=(x, y, z), size=(dx, 0, dz), uv=(u, v), inflate=0.0, flat=True))


# ---------------------------------------------------------------- paint helpers
def rect(d, x0, y0, x1, y1, c):
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=c)


def stripe_v(at, width, colour):
    return lambda d, w, h: rect(d, int(w * at) - width // 2, 0, int(w * at) - width // 2 + width, h, colour)


def band(at, height, colour):
    return lambda d, w, h: rect(d, 0, int(h * at), w, int(h * at) + height, colour)


def both(*fs):
    def paint(d, w, h):
        for f in fs:
            f(d, w, h)
    return paint


def buttons(x, n, colour, top=0.1, step=0.2):
    def paint(d, w, h):
        for k in range(n):
            cx, cy = int(w * x), int(h * (top + k * step))
            rect(d, cx, cy, cx + 2, cy + 2, colour)
    return paint


def face(skin, eye, brow, mouth=(120, 70, 60, 255), stubble=None, tired=False, child=False, hard=False, specs=False):
    def paint(d, w, h):
        ey = int(h * (0.48 if child else 0.42))
        for ex in (int(w * 0.17), int(w * 0.62)):
            ew = max(3, int(w * 0.21))
            rect(d, ex, ey, ex + ew, ey + 3, (226, 222, 214, 255))
            rect(d, ex + ew // 2 - 1, ey, ex + ew // 2 + 2, ey + 3, eye)
            rect(d, ex + ew // 2, ey + 1, ex + ew // 2 + 1, ey + 2, (12, 10, 10, 255))
            rect(d, ex - 1, ey - 3 + (1 if hard else 0), ex + ew + 1, ey - 1 + (1 if hard else 0), brow)
            if tired:
                rect(d, ex, ey + 4, ex + ew, ey + 5, shade(skin, 0.72))
        if specs:                                       # thin wire frames, painted round the eyes
            gold = (214, 178, 96, 255)
            for ex in (int(w * 0.17), int(w * 0.62)):
                ew = max(3, int(w * 0.21))
                d.rectangle([ex - 2, ey - 1, ex + ew + 1, ey + 4], outline=gold)
            d.line([int(w * 0.38) + 1, ey, int(w * 0.62) - 2, ey], fill=gold)
        rect(d, int(w * 0.46), ey + 2, int(w * 0.54), ey + 8, shade(skin, 0.86))
        my = int(h * 0.76)
        rect(d, int(w * 0.34), my, int(w * 0.66), my + 2, mouth)
        if stubble:
            r = random.Random(7)
            for _ in range(w * h // 9):
                i, j = r.randrange(w), r.randrange(int(h * 0.66), h)
                if not (int(w * 0.34) <= i < int(w * 0.66) and my <= j < my + 2):
                    d.point((i, j), fill=stubble)
    return paint


# ---------------------------------------------------------------- the people
def humanoid(m, k=1.0, shirt=(90, 90, 90), trousers=(40, 38, 40), boots=(30, 24, 20),
             skin=(196, 150, 120), hand=None, sleeve=None, forearm=None, broad=1.0):
    """the shared skeleton; returns a function that scales a length for this body"""
    n = lambda v: max(1, int(round(v * k)))
    sleeve = sleeve or shirt
    forearm = forearm or sleeve
    hand = hand or skin
    hip, waist, chest_w = n(28), n(10 * broad), n(13 * broad)
    m.bone('root', None, (0, 0, 0))
    m.bone('hips', 'root', (0, hip, 0))
    m.bone('torso', 'hips', (0, hip + n(1), 0))
    m.bone('chest', 'torso', (0, hip + n(9), 0))
    m.bone('neck', 'chest', (0, hip + n(19), 0))
    m.bone('head', 'neck', (0, hip + n(21), 0))
    m.box('hips', -waist / 2, hip - n(2), -n(3), waist, n(4), n(6), trousers)
    m.box('torso', -waist / 2, hip + n(1), -n(3), waist, n(9), n(6), shirt)
    m.box('chest', -chest_w / 2, hip + n(9), -n(3.6), chest_w, n(11), n(7), shirt)
    m.box('neck', -n(2), hip + n(19), -n(2), n(4), n(3), n(4), skin)
    for s, x in (('R', 1), ('L', -1)):
        leg_x = x * waist / 4
        m.bone('leg' + s, 'hips', (leg_x, hip - n(1), 0))
        m.bone('shin' + s, 'leg' + s, (leg_x, n(14), 0))
        m.box('leg' + s, leg_x - n(5) / 2, n(13), -n(2.5), n(5), n(14), n(5), trousers)
        m.box('shin' + s, leg_x - n(4) / 2, n(4), -n(2), n(4), n(10), n(4), trousers)
        m.box('shin' + s, leg_x - n(5) / 2, 0, -n(4.5), n(5), n(6), n(7), boots, noise=0.1)
        arm_x = x * (chest_w / 2 + n(2))
        top = hip + n(18)
        m.bone('arm' + s, 'chest', (arm_x - x * n(0.5), top, 0))
        m.bone('fore' + s, 'arm' + s, (arm_x, top - n(10), 0))
        m.bone('hand' + s, 'fore' + s, (arm_x, top - n(20), 0))
        m.box('arm' + s, arm_x - n(4) / 2, top - n(11), -n(2), n(4), n(13), n(4), sleeve)
        m.box('fore' + s, arm_x - n(4) / 2, top - n(20), -n(2), n(4), n(10), n(4), forearm, inflate=-0.25)
        m.box('hand' + s, arm_x - n(3) / 2, top - n(24), -n(1.5), n(3), n(4), n(3), hand)
    return n


def head(m, n, skin, paint, hair=None, beard=None, long_hair=0, bun=False, braids=False, hatted=False):
    base = m.bones[m.index['head']]['pivot'][1]
    w, h, d = n(10), n(11), n(9)
    m.box('head', -w / 2, base, -d / 2, w, h, d, skin, front=paint, noise=0.04)
    m.box('head', -n(1), base + n(3.6), -d / 2 - n(1), n(2), n(3), n(1), skin, noise=0.03)
    for x in (-w / 2 - n(1), w / 2):
        m.box('head', x, base + n(4), -n(1), n(1), n(3), n(2), skin)
    if hair:
        if not hatted:
            m.box('head', -w / 2 - 0.5, base + h - n(2), -d / 2 - 0.5, w + 1, n(3), d + 1, hair, noise=0.16)
        m.box('head', -w / 2 - 0.5, base + n(2) - long_hair, d / 2 - 1.4, w + 1, n(7) + long_hair, n(2), hair, noise=0.16)
        for x in (-w / 2 - 0.5, w / 2 - n(1) + 0.5):
            m.box('head', x, base + n(5), -n(1), n(1), n(4), d // 2 + 1, hair, noise=0.16)
    if bun:
        m.box('head', -n(3), base + n(6), d / 2, n(6), n(5), n(3), hair, noise=0.18)
    if braids:
        for x in (-w / 2 - n(1), w / 2 - n(1)):
            m.box('head', x, base - n(6), -n(0.5), n(2), n(10), n(2), hair, noise=0.2)
            m.box('head', x, base - n(6), -n(0.5), n(2), n(1), n(2), (180, 40, 46), inflate=0.2)
    if beard:
        m.box('head', -w / 2 + n(1), base - n(2), -d / 2 - 0.6, w - n(2), n(3), n(2), beard, noise=0.2)
        m.box('head', -w / 2 - 0.2, base, -d / 2 - 0.3, n(1), n(5), n(4), beard, noise=0.2)
        m.box('head', w / 2 - n(1) + 0.2, base, -d / 2 - 0.3, n(1), n(5), n(4), beard, noise=0.2)


def skirt(m, n, colour, length, trim=None, panels=True):
    """four hanging panels that swing with the legs"""
    hip = m.bones[m.index['hips']]['pivot'][1]
    w = n(12)
    paint = band(0.88, 3, trim) if trim else None
    for name, x, z, dx, dz in (('skirtF', -w / 2, -n(4.2), w, n(1)), ('skirtB', -w / 2, n(3.2), w, n(1)),
                               ('skirtR', w / 2 - n(0.5), -n(4), n(1), n(8)), ('skirtL', -w / 2 - n(0.5), -n(4), n(1), n(8))):
        m.bone(name, 'hips', (x + dx / 2, hip + 1, z + dz / 2))
        m.box(name, x, hip + 1 - length, z, dx, length, dz, colour, front=paint, back=paint, side=paint, noise=0.1)
    # only while sitting: cloth over the thighs, falling from the knees
    m.bone('p_lap', 'hips', (0, hip, 0))
    m.box('p_lap', -w / 2, hip - 3, -n(15), w, n(6), n(19), colour, noise=0.1)
    m.box('p_lap', -w / 2, hip + 1 - length + n(8), -n(16), w, length - n(11), n(2), colour, front=paint, side=paint,
          noise=0.1)


def agent():
    m = Model('agent')
    coat, dark, skin = (40, 46, 60), (24, 27, 36), (192, 148, 118)
    n = humanoid(m, shirt=coat, sleeve=coat, trousers=(30, 30, 36), boots=(28, 20, 16), skin=skin, hand=(34, 28, 24))
    head(m, n, skin, face(skin, (70, 84, 96, 255), (44, 32, 26, 255), stubble=(110, 82, 70, 255), tired=True, hard=True),
         hair=(48, 36, 28), hatted=True)
    hb = 49
    m.box('head', -8, hb + 9, -7.5, 16, 1, 15, dark)                           # brim
    m.box('head', -5.5, hb + 10, -5, 11, 5, 10, dark, front=band(0.62, 3, (74, 52, 40, 255)),
          back=band(0.62, 3, (74, 52, 40, 255)), side=band(0.62, 3, (74, 52, 40, 255)))
    # collar, shirt, tie and the badge
    def shirtfront(d, w, h):
        d.polygon([(w * 0.28, 0), (w * 0.72, 0), (w * 0.5, h * 0.8)], fill=(196, 192, 184, 255))
        d.polygon([(w * 0.46, h * 0.08), (w * 0.54, h * 0.08), (w * 0.56, h * 0.62), (w * 0.5, h * 0.76), (w * 0.44, h * 0.62)], fill=(110, 22, 26, 255))
        rect(d, int(w * 0.14), int(h * 0.38), int(w * 0.28), int(h * 0.58), (204, 164, 66, 255))
        rect(d, int(w * 0.18), int(h * 0.43), int(w * 0.24), int(h * 0.52), (250, 214, 112, 255))
    m.box('chest', -6.5, 37, -4.6, 13, 11, 1, coat, front=shirtfront)
    for x in (-7, 3):
        m.box('chest', x, 44, -5, 4, 4, 1, (52, 60, 78))                       # lapels
    m.box('chest', -8, 45, -4, 16, 3, 8, coat)                                 # shoulders
    m.box('torso', -6, 30, -4, 12, 3, 8, (52, 36, 24), front=both(stripe_v(0.5, 6, (190, 150, 70, 255))))
    for name, x, dx in (('tailR', 0.5, 6), ('tailL', -6.5, 6)):
        m.bone(name, 'hips', (x + dx / 2, 30, 3))
        m.box(name, x, 9, 3, dx, 21, 1, coat, back=stripe_v(0.5, 1, (18, 20, 28, 255)), noise=0.09)
        m.bone(name + 'f', 'hips', (x + dx / 2, 30, -3))
        m.box(name + 'f', x, 11, -4.4, dx, 19, 1, coat, front=buttons(0.15 if x > 0 else 0.75, 4, (150, 120, 60, 255)), noise=0.09)
    for x, t in ((6, 'tailsR'), (-7, 'tailsL')):
        m.bone(t, 'hips', (x + 0.5, 30, 0))
        m.box(t, x, 10, -3, 1, 20, 6, coat, noise=0.09)
    # lantern, held in the right hand (its own bone so it can hang straight)
    hx = m.bones[m.index['handR']]['pivot'][0]
    m.bone('lantern', 'handR', (hx, 24, -1))
    iron = (46, 40, 34)
    m.box('lantern', hx - 0.5, 20, -1.5, 1, 4, 1, iron)
    m.box('lantern', hx - 3, 19, -4, 6, 1, 6, iron)
    m.box('lantern', hx - 2, 13, -3, 4, 6, 4, (255, 186, 82), glow=True, noise=0.05,
          front=lambda d, w, h: rect(d, 2, 3, w - 2, h - 3, (255, 236, 168, 255)))
    for x in (hx - 3, hx + 2):
        for z in (-4, 1):
            m.box('lantern', x, 13, z, 1, 6, 1, iron)
    m.box('lantern', hx - 3, 12, -4, 6, 1, 6, iron)
    return m


def arthur(name='arthur', tool=True):
    m = Model(name)
    skin, shirt = (204, 156, 122), (132, 74, 48)
    n = humanoid(m, shirt=shirt, forearm=skin, trousers=(70, 58, 44), boots=(52, 34, 22), skin=skin, broad=1.12)
    head(m, n, skin, face(skin, (86, 60, 40, 255), (64, 40, 26, 255), stubble=(120, 82, 56, 255)),
         hair=(78, 50, 30), beard=(92, 60, 36))
    leather = (112, 76, 42)
    pocket = lambda d, w, h: (rect(d, int(w * .15), int(h * .45), int(w * .85), int(h * .9), (86, 56, 30, 255)),
                              rect(d, int(w * .3), int(h * .35), int(w * .4), int(h * .6), (160, 160, 164, 255)))
    m.box('chest', -5, 36, -4.8, 10, 9, 1, leather)
    for x in (-5, 3):
        m.box('chest', x, 44, -4.6, 2, 4, 1, leather)
    m.box('torso', -6, 29, -4.4, 12, 8, 1, leather, front=buttons(0.46, 1, (200, 170, 90, 255), top=0.1))
    for s, t in (('R', 1), ('L', -1)):
        m.bone('apron' + s, 'hips', (t * 3, 30, -3))
        m.box('apron' + s, 0 if t > 0 else -6, 15, -4.6, 6, 15, 1, leather, front=pocket)
    for s in ('R', 'L'):
        ax = m.bones[m.index['fore' + s]]['pivot'][0]
        m.box('arm' + s, ax - 2.5, 35, -2.5, 5, 2, 5, (156, 94, 62))            # rolled sleeve
    hx = m.bones[m.index['handR']]['pivot'][0]
    if not tool:
        return m
    m.bone('tool', 'handR', (hx, 23, 0))
    m.box('tool', hx - 0.5, 21, -10, 1, 2, 12, (128, 90, 50))
    m.box('tool', hx - 1.5, 19, -12, 3, 6, 3, (120, 122, 130))
    return m


def clara():
    m = Model('clara')
    skin, dress = (214, 168, 138), (82, 96, 118)
    n = humanoid(m, shirt=dress, forearm=skin, trousers=(60, 52, 60), boots=(48, 32, 24), skin=skin, broad=0.9)
    head(m, n, skin, face(skin, (70, 110, 100, 255), (92, 56, 30, 255), mouth=(160, 76, 70, 255)),
         hair=(140, 84, 40), long_hair=3, bun=True)
    skirt(m, n, dress, 23, trim=(196, 180, 150, 255))
    m.box('chest', -7, 42, -4.4, 14, 6, 8, (150, 58, 50), front=band(0.78, 2, (206, 170, 110, 255)), noise=0.14)  # shawl
    m.box('torso', -5, 29, -3.6, 10, 2, 7, (196, 180, 150))
    return m


def child(name, shirt, trousers, hair, girl):
    m = Model(name)
    skin = (222, 176, 146)
    n = humanoid(m, k=0.66, shirt=shirt, forearm=skin, trousers=trousers, boots=(56, 36, 26), skin=skin)
    # children have large heads
    head(m, lambda v: max(1, int(round(v * 0.82))), skin,
         face(skin, (74, 96, 130, 255), shade(hair, 0.8), mouth=(176, 88, 80, 255), child=True),
         hair=hair, braids=girl, long_hair=2 if girl else 0)
    if girl:
        skirt(m, n, shirt, 13, trim=(230, 214, 190, 255))
    else:
        for x in (-3, 2):
            m.box('chest', x, n(34), -n(4.4), 1, n(13), 1, (90, 56, 34))
    return m


def raider(name, cloth, weapon):
    m = Model(name)
    skin = (132, 140, 138)
    n = humanoid(m, shirt=cloth, trousers=(36, 34, 34), boots=(30, 26, 22), skin=skin, hand=(40, 34, 30), broad=1.2)
    def mask(d, w, h):
        rect(d, 0, int(h * 0.52), w, h, (34, 26, 26, 255))
        for ex in (int(w * .18), int(w * .62)):
            rect(d, ex, int(h * .38), ex + 5, int(h * .38) + 3, (226, 60, 40, 255))
        rect(d, 0, int(h * .26), w, int(h * .34), (20, 18, 18, 255))
    head(m, n, skin, mask)
    m.box('head', -6.5, 58, -6, 13, 4, 12, cloth, noise=0.15)                  # hood
    m.box('head', -6.5, 47, 3.5, 13, 11, 3, cloth, noise=0.15)
    for x in (-6.5, 5.5):
        m.box('head', x, 49, -5, 1, 10, 9, cloth, noise=0.15)
    m.box('chest', -8.5, 44, -4.5, 17, 5, 9, (74, 62, 48), front=buttons(0.2, 1, (150, 150, 150, 255)), noise=0.2)
    m.box('chest', -8, 37, -4.6, 16, 2, 9, (52, 34, 22))
    skirt(m, n, cloth, 15, trim=(30, 24, 20, 255))
    hx = m.bones[m.index['handR']]['pivot'][0]
    m.bone('weapon', 'handR', (hx, 23, 0))
    if weapon == 'torch':
        m.box('weapon', hx - 1, 18, -1, 2, 16, 2, (110, 76, 42))
        m.box('weapon', hx - 2, 34, -2, 4, 4, 4, (255, 132, 34), glow=True, noise=0.25)
        m.box('weapon', hx - 1, 38, -1, 2, 3, 2, (255, 214, 96), glow=True, noise=0.2)
    else:
        m.box('weapon', hx - 1, 15, -1, 2, 24, 2, (96, 66, 38))
        m.box('weapon', hx - 0.5, 30, -8, 1, 10, 7, (150, 154, 160), noise=0.12)
        m.box('weapon', hx - 0.5, 32, -10, 1, 6, 2, (196, 200, 206))
    return m


def resident(name, robe, trim, hair, skin, extra):
    """the six who stayed: heavy brows, long noses, hands folded out of sight"""
    m = Model('resident_' + name)
    n = humanoid(m, shirt=robe, trousers=(44, 34, 28), boots=(40, 28, 20), skin=skin, broad=1.08)
    head(m, n, skin, face(skin, (60, 120, 70, 255), (46, 32, 22, 255), tired=True, specs=extra == 'specs'), hair=hair,
         beard=hair if extra in ('hat', 'hood') and name == 'henry' else None,
         long_hair=4 if name in ('martha', 'agnes', 'rose') else 0, bun=name in ('martha', 'agnes'))
    m.box('head', -1.5, 49, -7.5, 3, 7, 3, shade(skin, 0.9)[:3])                # the long nose
    skirt(m, n, robe, 24, trim=trim + (255,))
    m.box('chest', -2.5, 30, -4.5, 5, 18, 1, trim, front=buttons(0.4, 4, (40, 30, 20, 255)))
    if extra == 'hat':
        m.bone('hat', 'head', (0, 58, 0))
        m.box('hat', -9, 58, -8.5, 18, 1, 17, (190, 158, 78), noise=0.2)
        m.box('hat', -5, 59, -5, 10, 4, 10, (190, 158, 78), front=band(0.6, 2, (110, 70, 40, 255)), noise=0.2)
    elif extra == 'hood':
        m.box('head', -6, 58, -5.5, 12, 3, 12, robe)
        m.box('head', -6, 47, 4, 12, 11, 3, robe)
        for x in (-6, 5):
            m.box('head', x, 49, -4, 1, 10, 8, robe)
    elif extra == 'apron':
        m.box('torso', -6, 30, -4.8, 12, 16, 1, (170, 164, 152), front=lambda d, w, h: rect(d, 5, 9, 12, 20, (106, 30, 28, 255)), noise=0.1)
    return m


# ---------------------------------------------------------------- batch A: the hunter, the families, the dead
def killer(name='killer'):
    """Arthur as he hunts: drawn out, grey, still wearing the apron, and his daughter's drawing"""
    m = Model(name)
    skin, shirt, leather = (150, 146, 138), (62, 40, 34), (70, 48, 30)
    n = humanoid(m, k=1.16, shirt=shirt, forearm=skin, trousers=(40, 32, 26), boots=(34, 22, 16), skin=skin,
                 hand=(112, 106, 100), broad=1.18)
    hip = m.bones[m.index['hips']]['pivot'][1]

    def dead_face(d, w, h):
        for ex in (int(w * .12), int(w * .58)):
            rect(d, ex, int(h * .34), ex + int(w * .3), int(h * .58), (14, 10, 10, 255))
        for i in range(int(w * .22), int(w * .8), 3):                           # a stitched mouth
            rect(d, i, int(h * .72), i + 1, int(h * .86), (30, 16, 14, 255))
        rect(d, int(w * .2), int(h * .78), int(w * .82), int(h * .78) + 1, (40, 12, 12, 255))
        rect(d, int(w * .68), int(h * .58), int(w * .72), h, (96, 20, 18, 255))
    head(m, n, skin, dead_face, hair=(52, 38, 28), long_hair=5, beard=(58, 44, 32), hatted=False)
    base = m.bones[m.index['head']]['pivot'][1]
    for x in (-3.2, 1.2):
        m.box('head', x, base + 6, -6.2, 2, 1, 1, (222, 236, 255), glow=True, noise=0.02)

    def drawing(d, w, h):
        ink = (40, 34, 30, 255)
        for i, (x, tall) in enumerate(((.18, .5), (.4, .46), (.62, .3), (.8, .26))):   # four of them
            cx, top = int(w * x), int(h * (.85 - tall))
            d.ellipse([cx - 2, top, cx + 2, top + 4], outline=ink)
            d.line([cx, top + 4, cx, int(h * .8)], fill=ink)
            d.line([cx - 3, top + 8, cx + 3, top + 8], fill=ink)
        d.line([2, int(h * .88), w - 3, int(h * .88)], fill=(70, 120, 60, 255))
    m.box('chest', -7, hip + 11, -5.6, 8, 8, 1, (218, 206, 178), front=drawing, noise=0.05)
    m.box('chest', -4, hip + 18.5, -6, 2, 2, 1, (130, 30, 26))                  # the pin
    rope = (150, 116, 72)
    for k in range(9):                                                          # the bell rope, over one shoulder
        m.box('chest', -8.5 + k * 1.8, hip + 22 - k * 1.5, -5, 3, 2, 1, rope, noise=0.22)
        m.box('chest', -8.5 + k * 1.8, hip + 22 - k * 1.5, 4, 3, 2, 1, rope, noise=0.22)
    for s, t, length in (('R', 1, 19), ('L', -1, 13)):
        m.bone('apron' + s, 'hips', (t * 3, hip + 2, -4))
        m.box('apron' + s, 0 if t > 0 else -7, hip + 2 - length, -5, 7, length, 1, leather, noise=0.2)
        hx, hy = m.bones[m.index['hand' + s]]['pivot'][:2]
        for i in range(3):                                                      # long fingers
            m.box('hand' + s, hx - 2 + i * 1.6, hy - 11, -1.6, 1, 7, 1, (86, 80, 76))
    hx, hy = m.bones[m.index['handR']]['pivot'][:2]
    m.bone('tool', 'handR', (hx, hy - 2, 0))
    m.box('tool', hx - 1, hy - 4, -18, 2, 2, 20, (78, 54, 32))
    m.box('tool', hx - 3, hy - 7, -21, 6, 8, 5, (76, 74, 78), noise=0.15)
    m.box('tool', hx - 3.2, hy - 7.2, -21.2, 6, 3, 2, (104, 22, 20), noise=0.25)
    return m


def shadow():
    """what is seen at the window: the same outline, and nothing of it but the eyes"""
    m = killer('killer_shadow')
    eyes = m.glow.getbbox()
    mask = m.glow.split()[3]
    dark = Image.new('RGBA', m.img.size, (7, 7, 10, 255))
    dark.putalpha(m.img.split()[3])
    dark.paste(m.glow, (0, 0), mask)
    m.img = dark
    return m


def woman(name, dress, shawl, hair, skin, trim, keys=False, specs=False):
    m = Model(name)
    n = humanoid(m, shirt=dress, forearm=skin, trousers=(60, 52, 60), boots=(44, 30, 22), skin=skin, broad=0.9)
    head(m, n, skin, face(skin, (80, 96, 110, 255), shade(hair, 0.7), mouth=(150, 74, 70, 255), tired=True, specs=specs),
         hair=hair, long_hair=2, bun=True)
    skirt(m, n, dress, 23, trim=trim + (255,))
    m.box('chest', -7, 42, -4.4, 14, 6, 8, shawl, front=band(0.76, 2, trim + (255,)), noise=0.14)
    m.box('torso', -5, 29, -3.6, 10, 2, 7, trim)
    if keys:
        gold = (206, 168, 70)
        m.box('hips', 3, 22, -5.4, 1, 6, 1, gold)
        for x in (1.6, 3.2, 4.8):
            m.box('hips', x, 19, -5.6, 1, 4, 1, gold)
    return m


def young_man(name, shirt, hair, skin):
    m = Model(name)
    n = humanoid(m, shirt=shirt, trousers=(52, 46, 58), boots=(48, 32, 22), skin=skin)
    head(m, n, skin, face(skin, (70, 110, 80, 255), shade(hair, 0.7)), hair=hair)
    m.box('chest', -6.8, 36, -4.4, 4, 11, 1, (104, 78, 50), front=buttons(0.4, 3, (180, 150, 90, 255)))
    m.box('chest', 2.8, 36, -4.4, 4, 11, 1, (104, 78, 50))
    m.box('neck', -2.6, 47, -2.6, 5, 2, 5, (150, 44, 38))
    return m


def splash(m, bones, drops, seed):
    """paints blood onto the fronts of the boxes of these bones"""
    r = random.Random(seed)
    d = ImageDraw.Draw(m.img)
    for bone in bones:
        for b in m.bones[m.index[bone]]['boxes']:
            (u, v), (dx, dy, dz) = b['uv'], [int(q) for q in b['size']]
            x0, y0, w, h = (u + dz) * S, (v + dz) * S, dx * S, dy * S
            if w < 8 or h < 8:
                continue
            cx, cy = x0 + r.randrange(w // 4, w - w // 4), y0 + r.randrange(h // 4, h - h // 4)
            for _ in range(drops):
                px = min(x0 + w - 2, max(x0, int(r.gauss(cx, w / 7))))
                py = min(y0 + h - 2, max(y0, int(r.gauss(cy, h / 7))))
                size = r.choice((1, 1, 2, 2, 3))
                d.rectangle([px, py, min(x0 + w - 1, px + size), min(y0 + h - 1, py + size)],
                            fill=(r.randrange(78, 132), 6, 8, 255))
            for _ in range(3):                                                  # runs
                px = min(x0 + w - 2, max(x0, int(r.gauss(cx, w / 8))))
                d.rectangle([px, cy, px + 1, min(y0 + h - 1, cy + r.randrange(4, h // 2 + 5))], fill=(84, 4, 6, 255))


def body(source, seed):
    """one of the six as they are found: eyes shut, colour gone, and hurt"""
    m = source
    m.name = m.name.replace('resident_', 'body_')
    skull = m.bones[m.index['head']]['boxes'][0]
    (u, v), (dx, dy, dz) = skull['uv'], skull['size']
    x0, y0, w, h = (u + dz) * S, (v + dz) * S, dx * S, dy * S
    d = ImageDraw.Draw(m.img)
    skin = m.img.getpixel((x0 + w // 2, y0 + int(h * .66)))
    ey = y0 + int(h * .42)
    for ex in (x0 + int(w * .17), x0 + int(w * .62)):
        rect(d, ex - 1, ey, ex + int(w * .23), ey + 5, shade(skin, 0.82))
        rect(d, ex, ey + 2, ex + int(w * .21), ey + 3, (40, 24, 22, 255))
    pale = Image.blend(m.img.convert('RGB'), Image.new('RGB', m.img.size, (120, 128, 140)), 0.2).convert('RGBA')
    pale.putalpha(m.img.split()[3])
    m.img = pale
    splash(m, ('chest', 'torso'), 130, seed)
    splash(m, ('head',), 30, seed + 1)
    return m


# ---------------------------------------------------------------- animation
def wave(t, mul=1.0, off=0.0):
    return math.sin((t * mul + off) * 2 * math.pi)


def legs(t, swing, knee, run=False):
    out = {}
    for s, off in (('R', 0.0), ('L', 0.5)):
        a = wave(t, 1, off)
        out['leg' + s] = (-swing * a - (8 if run else 0), 0, 0)
        # the knee folds while the leg travels forward
        out['shin' + s] = (knee * max(0.0, wave(t, 1, off + 0.25)) + 4, 0, 0)
    return out


def cloth(pose, sway=0.0):
    """coat tails, skirts and aprons follow whichever leg is forward or back"""
    front = min(pose.get('legR', (0,))[0], pose.get('legL', (0,))[0], 0)
    back = max(pose.get('legR', (0,))[0], pose.get('legL', (0,))[0], 0)
    for b in ('skirtF', 'tailRf', 'tailLf', 'apronR', 'apronL'):
        pose[b] = (front * 0.75, 0, 0)
    for b in ('skirtB', 'tailR', 'tailL'):
        pose[b] = (back * 0.8 + 3 + sway, 0, 0)
    return pose


def idle(t):
    b = wave(t)
    return cloth({'chest': (1.2 * b, 0, 0), 'head': (1.5 * wave(t, 1, 0.2), 3 * wave(t, 0.5), 0),
                  'armR': (1.5 * b, 0, 2.5), 'armL': (1.5 * b, 0, -2.5), 'foreR': (-6, 0, 0), 'foreL': (-6, 0, 0)},
                 wave(t, 1))


def walk(t):
    p = legs(t, 27, 48)
    p.update({'torso': (3, 5 * wave(t), 0), 'chest': (1, -8 * wave(t), 0), 'head': (-2, 3 * wave(t), 0),
              'armR': (22 * wave(t), 0, 4), 'armL': (-22 * wave(t), 0, -4),
              'foreR': (-18 + 6 * wave(t), 0, 0), 'foreL': (-18 - 6 * wave(t), 0, 0),
              'hips@': (0, abs(wave(t, 1, 0.25)) * 1.2 - 0.6, 0)})
    return cloth(p, 4 * abs(wave(t)))


def lantern_arm(p, lift=0.0, bob=0.0):
    p['armR'] = (-34 - lift + bob, 0, 9)
    p['foreR'] = (-48 - lift * 0.4, 0, 0)
    # the lantern always hangs straight down
    p['lantern'] = (82 + lift * 1.4 - bob, 0, -9)
    return p


def walk_lantern(t):
    p = legs(t, 22, 40)
    p.update({'torso': (5, 4 * wave(t), 0), 'chest': (2, -5 * wave(t), 0), 'head': (1, 2 * wave(t), 0),
              'armL': (-20 * wave(t), 0, -4), 'foreL': (-16, 0, 0),
              'hips@': (0, abs(wave(t, 1, 0.25)) * 1.0 - 0.5, 0)})
    return cloth(lantern_arm(p, bob=3 * wave(t, 2)), 5 * abs(wave(t)) + 2)


def stand_lantern(t):
    p = {'chest': (1.4 * wave(t), 0, 0), 'head': (0, 0, 0), 'armL': (2, 0, -3), 'foreL': (-8, 0, 0),
         'legR': (-3, 0, 3), 'legL': (4, 0, -3)}
    return cloth(lantern_arm(p, bob=1.5 * wave(t)), 2 * wave(t, 2))


def raise_lantern(t):
    """once: lift the light and look around"""
    k = min(1.0, t * 2.2)
    k = k * k * (3 - 2 * k)
    p = {'chest': (-2 * k, 0, 0), 'neck': (-6 * k, 0, 0),
         'head': (-12 * k, 34 * math.sin(max(0, t - 0.4) * 9) * (1 if t > 0.4 else 0), 0),
         'armL': (2, 0, -3), 'foreL': (-10, 0, 0), 'legR': (-4, 0, 3), 'legL': (5, 0, -3)}
    return cloth(lantern_arm(p, lift=52 * k))


def run(t):
    p = legs(t, 46, 88, run=True)
    p.update({'torso': (13, 7 * wave(t), 0), 'chest': (6, -10 * wave(t), 0), 'head': (-14, 0, 0),
              'armR': (48 * wave(t), 0, 8), 'armL': (-48 * wave(t), 0, -8), 'foreR': (-74, 0, 0),
              'foreL': (-74, 0, 0), 'hips@': (0, abs(wave(t, 1, 0.25)) * 2.6 - 1.2, 0)})
    return cloth(p, 14)


def hammer(t):
    # slow lift, quick blow
    k = t / 0.7 if t < 0.7 else 1 - (t - 0.7) / 0.3
    return cloth({'torso': (10 - 7 * k, -8 * k, 0), 'head': (16, 0, 0), 'armR': (-42 - 92 * k, 0, 8),
                  'foreR': (-30 - 40 * k, 0, 0), 'tool': (20, 0, 0), 'armL': (-52, 10, -6), 'foreL': (-34, 0, 0),
                  'legR': (-14, 0, 3), 'shinR': (10, 0, 0), 'legL': (10, 0, -3)})


def pull_bell(t):
    # both hands on the rope, hauling with the whole body
    k = (1 - math.cos(t * 2 * math.pi)) / 2
    return cloth({'torso': (-6 + 16 * k, 0, 0), 'chest': (5 * k, 0, 0), 'head': (-28 + 30 * k, 0, 0),
                  'armR': (-136 + 104 * k, 0, 17 - 3 * k), 'armL': (-130 + 102 * k, 0, -17 + 3 * k),
                  'foreR': (-10 - 66 * k, 0, 0), 'foreL': (-14 - 66 * k, 0, 0),
                  'legR': (-8 - 26 * k, 0, 5), 'shinR': (10 + 52 * k, 0, 0),
                  'legL': (8 - 20 * k, 0, -5), 'shinL': (12 + 46 * k, 0, 0), 'hips@': (0, -5 * k, 0)})


def lurk(t):
    """standing over you: bent, breathing, the head jerking now and then"""
    jerk = 1.0 if 0.6 < t < 0.64 or 0.68 < t < 0.7 else 0.0
    b = wave(t, 2)
    return cloth({'torso': (17 + 2 * b, 0, 0), 'chest': (13 + 2 * b, 0, 0), 'neck': (-14, 0, 0),
                  'head': (-12, 6 * wave(t), 10 * wave(t) + 26 * jerk), 'armR': (-22, 0, 9), 'armL': (-26 - 2 * b, 0, -9),
                  'foreR': (-12, 0, 0), 'foreL': (-20, 0, 0), 'tool': (38, 0, 0), 'legR': (-14, 0, 4),
                  'shinR': (22, 0, 0), 'legL': (6, 0, -4), 'shinL': (14, 0, 0), 'hips@': (0, -2, 0)})


def hunt(t):
    """coming for you: long uneven strides, one arm dragging the hammer"""
    p = legs(t, 34, 54)
    lurch = wave(t)
    p.update({'torso': (24, 9 * lurch, 6 * lurch), 'chest': (10, -6 * lurch, 0), 'neck': (-18, 0, 0),
              'head': (-12, 0, 15), 'armR': (12 - 8 * lurch, 0, 12), 'armL': (-62 - 22 * lurch, 0, -10),
              'foreR': (-8, 0, 0), 'foreL': (-30, 0, 0), 'tool': (62, 0, 0),
              'hips@': (0, abs(wave(t, 1, 0.25)) * 2.0 - 2.4, 0)})
    return cloth(p, 8)


def lunge(t):
    """once: the hammer goes up and comes down"""
    up = min(1.0, t / 0.55)
    down = min(1.0, max(0.0, (t - 0.62) / 0.14))
    return cloth({'torso': (-10 * up + 46 * down, 0, 0), 'head': (-8, 0, 12), 'armR': (-165 * up + 125 * down, 0, 10),
                  'armL': (-110 * up + 60 * down, 0, -18), 'foreR': (-40 * up + 20 * down, 0, 0),
                  'tool': (30 * down, 0, 0), 'legR': (-34 * down, 0, 4), 'shinR': (30 * down, 0, 0),
                  'legL': (18 * down, 0, -4), 'hips@': (0, -4 * down, 0)})


def dead_back(t):
    return {'root': (-90, 0, 0), 'root@': (0, 5, 0), 'head': (6, 34, 0), 'armR': (-8, 0, 62), 'armL': (4, 0, -28),
            'foreR': (-46, 0, 0), 'foreL': (-10, 0, 0), 'legR': (2, 0, 14), 'legL': (-4, 0, -6), 'shinL': (8, 0, 0)}


def dead_front(t):
    return {'root': (90, 0, 0), 'root@': (0, 6, 0), 'head': (-14, 72, 0), 'armR': (-158, 0, 14), 'armL': (-18, 0, -24),
            'foreR': (-34, 0, 0), 'legR': (0, 0, 10), 'legL': (6, 0, -12), 'shinR': (26, 0, 0)}


def dead_slump(t):
    """sat against a wall, chin on chest"""
    return {'root@': (0, -23, 0), 'torso': (10, 0, 6), 'chest': (14, 0, 5), 'neck': (18, 0, 0), 'head': (26, 8, 16),
            'legR': (-88, 7, 0), 'legL': (-84, -14, 0), 'shinL': (6, 0, 0), 'armR': (-14, 0, 16), 'armL': (-34, 0, -8),
            'foreR': (-8, 0, 0), 'foreL': (-52, 30, 0)}


def rope(t):
    """the bell rope, dragged down with each haul"""
    return {'head@': (0, -6 * (1 - math.cos(t * 2 * math.pi)) / 2, 0)}


def knock(t):
    # three hard knocks, then wait with an ear to the wood
    hit = max(0.0, math.sin(min(t, 0.6) / 0.6 * 3 * 2 * math.pi)) if t < 0.6 else 0.0
    wait = min(1.0, max(0.0, (t - 0.65) / 0.15)) * (1 - max(0.0, (t - 0.9) / 0.1))
    return cloth({'torso': (6, -10 * wait, 0), 'head': (4, -38 * wait, 10 * wait),
                  'armR': (-96 + 14 * hit, 0, 2), 'foreR': (-62 + 40 * hit, 0, 0),
                  'armL': (-68, 0, -4), 'foreL': (-22, 0, 0), 'legR': (-6, 0, 2), 'legL': (6, 0, -2)})


def cower(t):
    s = wave(t, 5) * 0.8
    return cloth({'torso': (24 + s, 0, 0), 'chest': (10, 0, 0), 'head': (20, 14 * wave(t, 0.5), 0),
                  'armR': (-64, -28, 4), 'armL': (-64, 28, -4), 'foreR': (-92 + s, 0, 0), 'foreL': (-92 - s, 0, 0),
                  'legR': (-16, 0, 3), 'shinR': (30, 0, 0), 'legL': (-10, 0, -3), 'shinL': (26, 0, 0),
                  'hips@': (0, -2.5, 0)})


def raider_walk(t):
    p = legs(t, 24, 40)
    p.update({'torso': (9, 6 * wave(t), 3 * wave(t)), 'head': (-6, -4 * wave(t), 0), 'armR': (-62 + 6 * wave(t, 2), 0, 10),
              'foreR': (-34, 0, 0), 'weapon': (88, 0, 0), 'armL': (-18 * wave(t), 0, -12), 'foreL': (-22, 0, 0),
              'hips@': (0, abs(wave(t, 1, 0.25)) * 1.4 - 0.8, 0)})
    return cloth(p, 6)


def stare(t):
    # almost still, and then the head tips
    tip = min(1.0, max(0.0, (t - 0.45) / 0.08)) * (1 - min(1.0, max(0.0, (t - 0.85) / 0.1)))
    return cloth({'chest': (0.6 * wave(t), 0, 0), 'head': (9, 0, 13 * tip), 'armR': (-24, 0, -3),
                  'armL': (-24, 0, 3), 'foreR': (-58, -46, 0), 'foreL': (-58, 46, 0)})


def ease(t, a, b):
    """0 before a, 1 after b, smooth between"""
    k = min(1.0, max(0.0, (t - a) / (b - a)))
    return k * k * (3 - 2 * k)


def blink(t, *at):
    return 1 if any(a <= t < a + 0.04 for a in at) else 0


def seated(p, drop=11):
    """on a seat half a block high: thighs level, shins down, clothes lying along the lap"""
    p['root@'] = (0, -drop, 0)
    for s in 'RL':
        p['leg' + s] = (-86, 0, 2 if s == 'R' else -2)
        p['shin' + s] = (86, 0, 0)
    for b in ('skirtF', 'skirtR', 'skirtL', 'apronR', 'apronL', 'tailRf', 'tailLf', 'tailsR', 'tailsL'):
        p[b] = (-82, 0, 0)
    for b in ('skirtB', 'tailR', 'tailL'):
        p[b] = (4, 0, 0)
    # toggles: the lap appears, the hanging skirt panels go
    for b in ('p_lap', 'skirtF', 'skirtB', 'skirtR', 'skirtL'):
        p[b + '!'] = 1
    return p


def kneel(p, k):
    """both knees to the ground, by the amount k"""
    p['root@'] = (0, -12 * k, 0)
    for s in 'RL':
        p['leg' + s] = (-4 * k, 0, 3 if s == 'R' else -3)
        p['shin' + s] = (94 * k, 0, 0)
    for b in ('skirtF', 'apronR', 'apronL', 'tailRf', 'tailLf'):
        p[b] = (-42 * k, 0, 0)
    for b in ('skirtB', 'tailR', 'tailL'):
        p[b] = (26 * k, 0, 0)
    return p


def sleep(t):
    b = wave(t)
    return {'hat!': 1, 'root': (-90, 0, 0), 'root@': (0, 5, 0), 'chest': (-2.2 * b, 0, 0), 'head': (8 + b, 16, 0),
            'armR': (-12 - b, 0, 6), 'armL': (-18 - b, 0, -6), 'foreR': (-18, 0, 0), 'foreL': (-40, 30, 0),
            'legR': (0, 0, 4), 'legL': (-6, 0, -4), 'shinL': (12, 0, 0), 'p_lids!': 1}


def sit(t):
    b = wave(t)
    return seated({'torso': (3 + b, 0, 0), 'head': (2 * wave(t, 1, 0.2), 12 * wave(t, 0.5), 0),
                   'armR': (-30 + b, 0, -4), 'armL': (-30 + b, 0, 4), 'foreR': (-44, 0, 0), 'foreL': (-44, 0, 0),
                   'p_lids!': blink(t, 0.3, 0.8)})


def eat(t):
    up = ease(t, 0.15, 0.4) - ease(t, 0.65, 0.9)
    chew = wave(t, 9) if up < 0.5 else 0.0
    return seated({'torso': (9 - 3 * up, 0, 0), 'head': (12 - 12 * up + 2.5 * chew, 0, 0),
                   'armR': (-34 - 10 * up, 0, -6 - 10 * up), 'foreR': (-46 - 82 * up, -28 * up, 0),
                   'armL': (-36, 0, 6), 'foreL': (-50, 12, 0), 'p_food!': 1})


def work(t):
    """standing at a table: kneading, sorting, scraping"""
    a, b = wave(t), wave(t, 1, 0.5)
    return cloth({'torso': (17 + 3 * wave(t, 2), 4 * a, 0), 'head': (20, 5 * a, 0),
                  'armR': (-44 - 12 * a, 0, -5), 'armL': (-44 - 12 * b, 0, 5), 'foreR': (-34 + 16 * a, 0, 0),
                  'foreL': (-34 + 16 * b, 0, 0), 'legR': (-3, 0, 4), 'legL': (3, 0, -4)})


def chop(t):
    up = ease(t, 0.0, 0.55) - ease(t, 0.6, 0.74)
    return cloth({'torso': (24 - 34 * up, -8 * up, 0), 'head': (14 - 10 * up, 0, 0),
                  'armR': (-48 - 112 * up, 0, -8), 'armL': (-52 - 104 * up, 0, 12), 'foreR': (-18 - 40 * up, 0, 0),
                  'foreL': (-22 - 40 * up, 0, 0), 'legR': (-16, 0, 5), 'shinR': (18, 0, 0),
                  'legL': (12, 0, -5), 'shinL': (6, 0, 0), 'hips@': (0, -2, 0), 'p_axe!': 1})


def sneak(t):
    """low and careful, checking over the shoulder"""
    p = legs(t, 22, 34)
    for s in 'RL':
        x, y, z = p['leg' + s]
        p['leg' + s] = (x - 22, y, z)
        x, y, z = p['shin' + s]
        p['shin' + s] = (x + 38, y, z)
    look = ease(t, 0.52, 0.62) - ease(t, 0.86, 0.96)
    p.update({'hips@': (0, -5 + abs(wave(t, 1, 0.25)), 0), 'torso': (26, 6 * wave(t) + 16 * look, 0),
              'chest': (8, 14 * look, 0), 'neck': (-14, 22 * look, 0), 'head': (-10, 58 * look, 0),
              'armR': (-34 + 8 * wave(t), 0, 14), 'armL': (-34 - 8 * wave(t), 0, -14),
              'foreR': (-52, 0, 0), 'foreL': (-52, 0, 0), 'p_lids!': blink(t, 0.4)})
    return cloth(p, 6)


def wash(t):
    """knelt at a bucket, scrubbing hard at something that will not come off"""
    look = ease(t, 0.66, 0.72) - ease(t, 0.88, 0.95)
    rub = wave(t, 8) * (1 - look)
    return kneel({'torso': (24 - 10 * look, 20 * look, 0), 'chest': (12 - 6 * look, 14 * look, 0),
                  'head': (14 - 24 * look, 56 * look, 0), 'armR': (-52 - 9 * rub, 0, -10),
                  'armL': (-52 + 9 * rub, 0, 10), 'foreR': (-16 + 14 * rub, 0, 0), 'foreL': (-16 - 14 * rub, 0, 0),
                  'p_basin!': 1, 'p_rag!': 1}, 1.0)


def hide(t):
    """once: look about, put the bundle down, push it away, get up as if nothing happened"""
    down = ease(t, 0.3, 0.45) - ease(t, 0.8, 0.93)
    look = (ease(t, 0.04, 0.09) - ease(t, 0.14, 0.19)) - (ease(t, 0.18, 0.23) - ease(t, 0.28, 0.32)) \
        + (ease(t, 0.92, 0.95) - ease(t, 0.98, 1.0))
    put = ease(t, 0.48, 0.58)
    push = math.sin(max(0.0, min(1.0, (t - 0.62) / 0.14)) * 4 * math.pi)
    held = 1 if t < 0.6 else 0
    arms = down if t > 0.4 else 0.0
    return kneel({'torso': (6 + 28 * down, 22 * look, 0), 'chest': (8 * down, 12 * look, 0),
                  'head': (8 + 6 * down, 58 * look, 0),
                  'armR': (-14 - 36 * arms - 20 * put * down - 12 * push, 0, -8),
                  'armL': (-14 - 36 * arms - 14 * put * down - 12 * push, 0, 8),
                  'foreR': (-64 + 44 * arms, 0, 0), 'foreL': (-70 + 48 * arms, 0, 0),
                  'p_bundle!': held, 'p_dropped!': 1 - held}, down)


def nervous(t):
    """asked where they were: wringing hands, eyes anywhere but on you, a wipe of the brow"""
    wipe = ease(t, 0.52, 0.6) - ease(t, 0.72, 0.8)
    gulp = ease(t, 0.3, 0.33) - ease(t, 0.36, 0.4)
    eyes = (ease(t, 0.08, 0.12) - ease(t, 0.22, 0.26)) - (ease(t, 0.4, 0.44) - ease(t, 0.5, 0.54)) \
        + (ease(t, 0.84, 0.87) - ease(t, 0.93, 0.96))
    wring = wave(t, 9)
    return cloth({'torso': (2, 5 * wave(t, 2), 3 * wave(t)), 'head': (10 - 9 * gulp + 6 * wipe, 30 * eyes, 7 * eyes),
                  'armR': (-30 - 66 * wipe, 0, -12 + 16 * wipe), 'foreR': (-64 - 52 * wipe + 5 * wring, -40, 0),
                  'armL': (-30, 0, 12), 'foreL': (-64 - 5 * wring, 40, 0),
                  'legR': (-4 * max(0, wave(t, 3)), 0, 2), 'shinR': (10 * max(0, wave(t, 3)), 0, 0), 'legL': (0, 0, -2),
                  'p_lids!': blink(t, 0.02, 0.1, 0.27, 0.34, 0.47, 0.66, 0.9)})


ANIMS = {'idle': (idle, 4.0, True), 'walk': (walk, 1.15, True), 'walk_lantern': (walk_lantern, 1.4, True),
         'stand_lantern': (stand_lantern, 4.0, True), 'raise_lantern': (raise_lantern, 4.0, False),
         'run': (run, 0.66, True), 'hammer': (hammer, 1.1, True), 'pull_bell': (pull_bell, 1.3, True),
         'knock': (knock, 1.8, True), 'rope': (rope, 1.3, True), 'lurk': (lurk, 4.0, True), 'hunt': (hunt, 1.4, True),
         'lunge': (lunge, 1.6, False), 'dead_back': (dead_back, 1.0, False), 'dead_front': (dead_front, 1.0, False),
         'dead_slump': (dead_slump, 1.0, False), 'cower': (cower, 3.0, True), 'raider_walk': (raider_walk, 1.25, True),
         'stare': (stare, 5.0, True), 'sleep': (sleep, 5.0, True), 'sit': (sit, 5.0, True), 'eat': (eat, 2.6, True),
         'work': (work, 1.8, True), 'chop': (chop, 1.6, True), 'sneak': (sneak, 2.4, True), 'wash': (wash, 4.0, True),
         'hide': (hide, 6.0, False), 'nervous': (nervous, 5.0, True)}


# ---------------------------------------------------------------- writing it out
def export(m, anim_list=None):
    names = [b['name'] for b in m.bones]
    sampled = {}
    for an, (fn, length, loop) in (ANIMS if anim_list is None else anim_list).items():
        n = max(24, int(length * 20))
        frames = [fn(i / n) for i in range(n + 1)]
        sampled[an] = (length, loop, frames)

    parts = []
    for b in m.bones:
        o = b['pivot']
        if b['parent'] < 0:
            pivot = [-o[0], 24 - o[1], o[2]]
        else:
            po = m.bones[b['parent']]['pivot']
            pivot = [-(o[0] - po[0]), -(o[1] - po[1]), o[2] - po[2]]
        boxes = []
        for c in b['boxes']:
            (x, y, z), (dx, dy, dz) = c['at'], c['size']
            lift = 0.0 if c.get('flat') else round((len(boxes) * 5 + m.index[b['name']] * 3) % 11 * 0.018, 3)
            boxes.append([c['uv'][0], c['uv'][1], o[0] - (x + dx), o[1] - (y + dy), z - o[2], dx, dy, dz, c['inflate'] + lift])
        parts.append(dict(name=b['name'], parent=b['parent'], pivot=pivot, rot=[0, 0, 0], boxes=boxes))

    anims = []
    for an, (length, loop, frames) in sampled.items():
        tracks, moves = [], []
        keys = sorted({k for f in frames for k in f})
        for key in keys:
            bone = key.rstrip('@')
            if bone not in names:
                continue
            values = [f.get(key, (0, 0, 0)) for f in frames]
            if key.endswith('@'):
                moves.append(dict(part=names.index(bone), keys=[[round(-v[0], 4), round(-v[1], 4), round(v[2], 4)] for v in values]))
            else:
                # poses are written for the model as the game sees it: negative x swings a limb forward
                tracks.append(dict(part=names.index(bone), keys=[[round(math.radians(c), 5) for c in v] for v in values]))
        show = [dict(part=names.index(key[:-1]), keys=[f.get(key, 0) for f in frames])
                for key in keys if key.endswith('!') and key[:-1] in names]
        anims.append(dict(name=an, length=length, loop=loop, tracks=tracks, moves=moves, show=show))

    os.makedirs(ASSETS + '/actors', exist_ok=True)
    os.makedirs(ASSETS + '/textures/entity', exist_ok=True)
    json.dump(dict(tw=m.tw, th=m.tw, glow=m.glows, parts=parts, anims=anims),
              open(f'{ASSETS}/actors/{m.name}.json', 'w'), separators=(',', ':'))
    m.img.save(f'{ASSETS}/textures/entity/{m.name}.png')
    if m.glows:
        m.glow.save(f'{ASSETS}/textures/entity/{m.name}_glow.png')
    bbmodel(m, sampled, names)


def bbmodel(m, sampled, names):
    """the same model as a Blockbench project, for opening and editing by hand"""
    uid = lambda *k: str(uuid.uuid5(uuid.NAMESPACE_URL, '/'.join(str(x) for x in (m.name,) + k)))
    elements, groups = [], []
    for i, b in enumerate(m.bones):
        children = []
        for j, c in enumerate(b['boxes']):
            (x, y, z), (dx, dy, dz) = c['at'], c['size']
            elements.append(dict(name=b['name'], type='cube', uuid=uid(i, j), box_uv=True, uv_offset=list(c['uv']),
                                 inflate=c['inflate'], origin=list(b['pivot']), **{'from': [x, y, z], 'to': [x + dx, y + dy, z + dz]}))
            children.append(uid(i, j))
        groups.append(dict(name=b['name'], uuid=uid(i), origin=list(b['pivot']), children=children))
    for i, b in enumerate(m.bones):
        if b['parent'] >= 0:
            groups[b['parent']]['children'].append(groups[i])
    animations = []
    for an, (length, loop, frames) in sampled.items():
        animators = {}
        for key in sorted({k for f in frames for k in f}):
            bone, channel = (key[:-1], 'position') if key.endswith('@') else (key, 'rotation')
            if bone not in names:
                continue
            a = animators.setdefault(uid(names.index(bone)), dict(name=bone, type='bone', keyframes=[]))
            n = len(frames) - 1
            for i in range(0, n + 1, 3):
                v = frames[i].get(key, (0, 0, 0))
                if channel == 'rotation':
                    v = (-v[0], -v[1], v[2])
                a['keyframes'].append(dict(channel=channel, time=round(i / n * length, 3), interpolation='catmullrom',
                                           uuid=uid(an, key, i), data_points=[dict(x=round(v[0], 3), y=round(v[1], 3), z=round(v[2], 3))]))
        animations.append(dict(uuid=uid(an), name=an, loop='loop' if loop else 'once', length=length, animators=animators))
    buf = io.BytesIO()
    m.img.save(buf, 'PNG')
    os.makedirs(HERE + '/models', exist_ok=True)
    json.dump(dict(meta=dict(format_version='4.10', model_format='free', box_uv=True), name=m.name,
                   resolution=dict(width=m.tw, height=m.tw), elements=elements, outliner=[g for g, b in zip(groups, m.bones) if b['parent'] < 0],
                   textures=[dict(name=m.name + '.png', uuid=uid('tex'), width=m.tw * m.s, height=m.tw * m.s, uv_width=m.tw,
                                  uv_height=m.tw, source='data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode())],
                   animations=animations),
              open(f'{HERE}/models/{m.name}.bbmodel', 'w'), separators=(',', ':'))


def bell_rope():
    m = Model('bell_rope')
    m.bone('root', None, (0, 0, 0))
    m.bone('head', 'root', (0, 24, 0))
    hemp = (176, 138, 84)
    twist = lambda d, w, h: [rect(d, 0, j, w, j + 2, (120, 90, 52, 255)) for j in range(0, h, 7)]
    m.box('head', -1, 24, -1, 2, 52, 2, hemp, front=twist, back=twist, side=twist, noise=0.16)
    m.box('head', -2, 20, -2, 4, 5, 4, hemp, noise=0.22)
    return m


def props(m):
    """things that appear only while an animation asks for them (names start with p_)"""
    head_box = m.bones[m.index['head']]['boxes'][0]
    (x0, y0, z0), (w, h, d) = head_box['at'], head_box['size']
    u, v = head_box['uv']
    skin = shade(m.img.getpixel(((u + d // 2) * S, (v + d + h // 2) * S)), 1.12)[:3]
    eye_top = y0 + h * (1 - (0.48 if h < 11 else 0.42))
    m.bone('p_lids', 'head', (0, y0, 0))
    for at in (0.15, 0.6):
        m.box('p_lids', x0 + w * at, eye_top - 2, z0 - 0.35, 2, 2, 1, skin, noise=0.02,
              front=lambda d_, fw, fh: rect(d_, 0, fh - 1, fw, fh, (46, 28, 22, 255)))
    hx, hy = m.bones[m.index['handR']]['pivot'][:2]
    m.bone('p_food', 'handR', (hx, hy, 0))
    m.box('p_food', hx - 2, hy - 5, -4, 4, 3, 5, (168, 116, 58), noise=0.2)
    m.bone('p_rag', 'handR', (hx, hy, 0))
    m.box('p_rag', hx - 2.5, hy - 6, -3, 5, 4, 5, (178, 166, 150), noise=0.22,
          front=lambda d_, fw, fh: rect(d_, 1, 2, fw - 3, fh - 1, (112, 16, 16, 255)))
    m.bone('p_axe', 'handR', (hx, hy - 2, 0))
    m.box('p_axe', hx - 1, hy - 3, -14, 2, 2, 17, (110, 78, 46), noise=0.15)
    m.box('p_axe', hx - 1, hy - 8, -15, 2, 7, 4, (150, 154, 160), noise=0.12)
    cloth_ = (126, 108, 82)
    stain = lambda d_, fw, fh: (rect(d_, 3, 2, fw // 2 + 3, fh - 4, (104, 14, 14, 255)),
                                rect(d_, 0, fh // 2, fw, fh // 2 + 2, (70, 50, 34, 255)))
    m.bone('p_bundle', 'handR', (hx, hy, 0))
    m.box('p_bundle', hx - 4, hy - 8, -5, 8, 6, 7, cloth_, front=stain, top=stain, side=stain, noise=0.18)
    m.bone('p_dropped', None, (0, 0, 0))                          # on the floor, whatever the body does
    m.box('p_dropped', -2, 0, -20, 8, 5, 7, cloth_, front=stain, top=stain, side=stain, noise=0.18)
    wood, rim = (104, 74, 46), (70, 70, 74)
    hoop = band(0.25, 2, rim + (255,))
    m.bone('p_basin', None, (0, 0, 0))                          # on the floor, whatever the body does
    m.box('p_basin', -7, 0, -22, 14, 8, 12, wood, front=hoop, back=hoop, side=hoop, noise=0.16,
          top=lambda d_, fw, fh: (rect(d_, 3, 3, fw - 3, fh - 3, (104, 36, 38, 255)),
                                  rect(d_, 8, 6, fw // 2, fh // 2, (132, 52, 50, 255))))
    return m


def everyone_alive():
    people = [bell_rope(), agent(), arthur(tool=False), arthur('arthur_builder'), clara(),
            child('lily', (170, 62, 72), (120, 96, 90), (150, 96, 44), True),
            child('noah', (78, 108, 76), (74, 58, 44), (96, 62, 36), False),
            raider('raider_torch', (58, 40, 40), 'torch'), raider('raider_axe', (46, 48, 52), 'axe'),
            resident('tom', (122, 92, 52), (86, 120, 60), (80, 56, 32), (188, 142, 112), 'hat'),
            resident('martha', (150, 140, 128), (128, 40, 40), (126, 118, 112), (192, 150, 124), 'specs'),
            resident('george', (94, 46, 110), (196, 160, 70), (60, 44, 34), (180, 138, 110), 'hood'),
            resident('rose', (84, 86, 92), (44, 44, 50), (120, 58, 32), (198, 154, 124), 'apron'),
            resident('henry', (168, 160, 148), (120, 36, 32), (44, 32, 26), (178, 128, 100), 'apron'),
            resident('agnes', (74, 92, 72), (150, 122, 80), (168, 160, 152), (194, 152, 128), 'hood')]
    return people


def everyone():
    people = everyone_alive()
    batch_a = [killer(), shadow(),
               woman('edith', (74, 58, 82), (60, 62, 70), (170, 166, 160), (196, 154, 130), (188, 160, 110), keys=True, specs=True),
               woman('ella', (150, 110, 66), (92, 104, 76), (96, 56, 30), (208, 162, 132), (214, 196, 160)),
               young_man('peter', (74, 100, 122), (110, 74, 40), (200, 154, 122)),
               child('ivy', (112, 92, 140), (90, 80, 70), (122, 56, 30), True)]
    dead = [body(r, 100 + i) for i, r in enumerate(p for p in everyone_alive() if p.name.startswith('resident_'))]
    for m in people + batch_a:
        if m.name.startswith('resident_') or m.name in ('edith', 'ella', 'peter', 'ivy', 'arthur'):
            props(m)
    return people + batch_a + dead


if __name__ == '__main__':
    for model in everyone():
        export(model)
        print(f'{model.name:18s} bones {len(model.bones):3d} boxes {sum(len(b["boxes"]) for b in model.bones):3d}')

"""The evidence: things left lying about for the agent to find. Same author space as make_actors.py
(32 units to a block). Each is its own small model with its own finely painted texture."""
import math, random

from make_actors import Model, band, both, export, rect, shade

BLOOD, DARK_BLOOD = (122, 12, 14, 255), (74, 6, 10, 255)
MUD, DRY_MUD = (62, 44, 28, 255), (96, 74, 50, 255)
INK = (52, 38, 30, 255)
IRON, IRON_LIGHT = (74, 76, 82), (150, 154, 162)


def model(name):
    m = Model('ev_' + name, tw=128, s=4)
    m.bone('root', None, (0, 0, 0))
    return m


def blot(d, rng, cx, cy, r, colour, rough=0.28):
    """an uneven spot"""
    pts = [(cx + math.cos(a) * r * (1 + rng.uniform(-rough, rough)), cy + math.sin(a) * r * (1 + rng.uniform(-rough, rough)))
           for a in (k * math.pi / 9 for k in range(18))]
    d.polygon(pts, fill=colour)


def speckle(d, rng, w, h, colour, n):
    for _ in range(n):
        x, y = rng.randrange(w), rng.randrange(h)
        if d._image.getpixel((x, y))[3]:
            d.point((x, y), fill=colour)


def footprint():
    m, rng = model('footprint'), random.Random(1)

    def one(d, w, h):
        d.ellipse([w * .18, 0, w * .82, h * .56], fill=MUD)            # sole
        d.ellipse([w * .26, h * .66, w * .74, h - 1], fill=MUD)        # heel
        rect(d, int(w * .32), int(h * .5), int(w * .66), int(h * .7), DRY_MUD)
        for k in range(4):                                             # the tread
            rect(d, int(w * .2), int(h * (.08 + k * .11)), int(w * .8), int(h * (.08 + k * .11)) + 2, (0, 0, 0, 0))
        rect(d, int(w * .44), int(h * .74), int(w * .56), int(h * .92), DRY_MUD)   # the nail in the heel
        speckle(d, rng, w, h, DRY_MUD, 60)

    for k, (x, z) in enumerate(((1, 8), (-6, -2), (1, -12), (-6, -22))):
        m.sheet('root', x, 0.15 + k * 0.01, z, 5, 10, one)
    return m


def blood():
    m, rng = model('blood'), random.Random(2)

    def pool(d, w, h):
        blot(d, rng, w * .45, h * .52, w * .3, BLOOD)
        blot(d, rng, w * .58, h * .4, w * .2, BLOOD)
        blot(d, rng, w * .42, h * .54, w * .17, DARK_BLOOD)
        for _ in range(26):
            a, r = rng.uniform(0, 6.3), rng.uniform(.34, .47)
            blot(d, rng, w * (.5 + math.cos(a) * r), h * (.5 + math.sin(a) * r), rng.uniform(1, 3.4), BLOOD)
        d.line([w * .52, h * .48, w * .97, h * .16], fill=BLOOD, width=3)   # a flick from the swing
        rect(d, int(w * .34), int(h * .4), int(w * .38), int(h * .43), (190, 90, 90, 255))

    m.sheet('root', -16, 0.12, -16, 32, 32, pool)
    return m


def handprint():
    m, rng = model('handprint'), random.Random(3)

    def hand(d, w, h):
        blot(d, rng, w * .5, h * .68, w * .23, BLOOD, .14)
        for x, y, x2, y2 in ((.32, .6, .16, .24), (.44, .55, .38, .08), (.56, .55, .6, .07), (.66, .6, .8, .18),
                             (.32, .76, .06, .62)):
            d.line([w * x, h * y, w * x2, h * y2], fill=BLOOD, width=max(3, w // 11))
            blot(d, rng, w * x2, h * y2, w * .055, BLOOD, .1)
        d.line([w * .5, h * .86, w * .56, h - 1], fill=DARK_BLOOD, width=3)       # smeared as it pulled away
        speckle(d, rng, w, h, (0, 0, 0, 0), 120)

    m.sheet('root', -7, 0.14, -8, 14, 16, hand)
    return m


def fingerprint():
    m, rng = model('fingerprint'), random.Random(4)

    def whorl(d, w, h):
        d.rectangle([0, 0, w - 1, h - 1], fill=(205, 200, 188, 255))            # the dusted patch
        speckle(d, rng, w, h, (150, 146, 138, 255), 160)
        cx, cy = w * .5, h * .52
        for k in range(7):
            rx, ry = 2 + k * w * .058, 3 + k * h * .058
            d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 40 * k % 130, 40 * k % 130 + 300, fill=(30, 28, 30, 255), width=1)
        for x, y in ((2, 2), (w - 7, 2), (2, h - 7), (w - 7, h - 7)):           # evidence corner marks
            rect(d, x, y, x + 5, y + 2, (170, 30, 30, 255))

    m.sheet('root', -6, 0.16, -7, 12, 14, whorl)
    return m


def hammer():
    m = model('hammer')
    wood = (112, 80, 48)
    m.box('root', -1, 0, -6, 2, 2, 20, wood, noise=0.16, top=both(band(0.62, 8, (60, 34, 20, 255))))
    m.box('root', -5, 0, -11, 10, 5, 5, IRON, noise=0.18,
          top=lambda d, w, h: rect(d, w - 16, 0, w, h, BLOOD), front=lambda d, w, h: rect(d, w - 14, 0, w, h, DARK_BLOOD),
          side=lambda d, w, h: rect(d, 0, h - 6, w, h, DARK_BLOOD))
    m.sheet('root', 0, 0.1, -16, 12, 12, lambda d, w, h: blot(d, random.Random(5), w * .5, h * .5, w * .36, BLOOD))
    return m


def knife():
    m = model('knife')
    stain = lambda d, w, h: (d.polygon([(0, 0), (w, 0), (w, h // 2), (0, h * 2 // 3)], fill=BLOOD),
                             d.line([w // 2, 2, w // 2, h - 3], fill=DARK_BLOOD, width=2))
    m.box('root', -1.5, 0, -11, 3, 1, 12, IRON_LIGHT, top=stain, noise=0.06)
    m.box('root', -0.5, 0, -13, 1, 1, 2, IRON_LIGHT)
    m.box('root', -3, 0, 1, 6, 2, 2, IRON, noise=0.14)
    m.box('root', -1.5, 0, 3, 3, 2, 8, (70, 44, 30), noise=0.14, top=both(band(0.25, 3, (190, 160, 90, 255)),
                                                                         band(0.7, 3, (190, 160, 90, 255))))
    return m


def paper(rng, tone=(222, 208, 170, 255), torn=False, lines=True):
    def paint(d, w, h):
        d.rectangle([0, 0, w - 1, h - 1], fill=tone, outline=(150, 132, 98, 255))
        speckle(d, rng, w, h, (196, 178, 138, 255), w * h // 16)
        if lines:
            for y in range(6, h - 5, 5):
                x = 4
                end = w - 4 - rng.randrange(w // 3)
                while x < end:
                    n = rng.randrange(2, 7)
                    d.line([x, y, min(end, x + n), y + rng.choice((0, 0, 1))], fill=INK, width=1)
                    x += n + 2
        if torn:
            edge = [(x, h - 1 - rng.randrange(1, 9)) for x in range(0, w + 1, 3)]
            d.polygon(edge + [(w, h), (0, h)], fill=(0, 0, 0, 0))
    return paint


def pages():
    m, rng = model('pages'), random.Random(6)
    m.sheet('root', -12, 0.1, -9, 11, 15, paper(rng, torn=True))
    m.sheet('root', 0, 0.2, -13, 11, 15, paper(rng, (206, 190, 150, 255), torn=True))
    m.sheet('root', -4, 0.3, -1, 11, 14,
            both(paper(rng, torn=True), lambda d, w, h: blot(d, rng, w * .75, h * .22, 5, BLOOD)))
    return m


def letter():
    m, rng = model('letter'), random.Random(7)

    def envelope(d, w, h):
        d.rectangle([0, 0, w - 1, h - 1], fill=(188, 166, 122, 255), outline=(112, 92, 62, 255))
        d.line([0, 0, w // 2, h * .55], fill=(122, 100, 68, 255), width=2)
        d.line([w - 1, 0, w // 2, h * .55], fill=(122, 100, 68, 255), width=2)
        d.ellipse([w * .42, h * .42, w * .58, h * .68], fill=(134, 22, 24, 255))      # the wax, broken
        d.line([w * .49, h * .42, w * .53, h * .68], fill=(188, 166, 122, 255), width=1)

    m.sheet('root', -3, 0.1, -10, 13, 17, paper(rng))
    m.box('root', -10, 0.2, -2, 16, 1, 11, (188, 166, 122), top=envelope, noise=0.03)
    return m


def diary():
    m, rng = model('diary'), random.Random(8)
    leather = (86, 42, 30)
    gold = (196, 160, 82, 255)

    def cover(d, w, h):
        d.rectangle([3, 3, w - 4, h - 4], outline=gold)
        d.line([w * .5, h * .18, w * .5, h * .42], fill=gold, width=2)                # a house, scratched in
        d.polygon([(w * .3, h * .36), (w * .5, h * .22), (w * .7, h * .36)], outline=gold)
        d.rectangle([w * .36, h * .36, w * .64, h * .52], outline=gold)
        speckle(d, rng, w, h, (58, 26, 20, 255), 90)

    m.box('root', -6, 0, -8, 12, 1, 16, leather, noise=0.12)
    m.box('root', -5, 1, -7, 11, 2, 14, (214, 200, 164), noise=0.05,
          front=lambda d, w, h: [rect(d, 0, y, w, y + 1, (150, 134, 100, 255)) for y in range(1, h, 2)],
          side=lambda d, w, h: [rect(d, 0, y, w, y + 1, (150, 134, 100, 255)) for y in range(1, h, 2)])
    m.box('root', -6, 3, -8, 12, 1, 16, leather, top=cover, noise=0.12)
    m.box('root', -7, 0, -8, 1, 4, 16, leather, noise=0.12)                           # spine
    m.box('root', 1, 4, -1, 7, 1, 3, (52, 30, 20))                                    # strap and clasp
    m.box('root', 6, 0, -1, 2, 4, 3, (52, 30, 20))
    m.box('root', 4, 4.4, -0.5, 2, 1, 2, (190, 158, 80))
    return m


def drawing():
    m, rng = model('drawing'), random.Random(9)

    def art(d, w, h):
        paper(rng, (232, 226, 206, 255), lines=False)(d, w, h)
        d.ellipse([w * .06, h * .06, w * .2, h * .22], outline=(214, 160, 30, 255), width=2)
        d.rectangle([w * .34, h * .5, w * .66, h * .82], outline=(150, 74, 30, 255), width=2)     # home
        d.polygon([(w * .3, h * .52), (w * .5, h * .3), (w * .7, h * .52)], outline=(170, 40, 34, 255), width=2)
        d.rectangle([w * .46, h * .64, w * .54, h * .82], fill=(110, 60, 30, 255))
        for x, s_, c in ((.14, 1.0, (40, 80, 150, 255)), (.24, .7, (60, 120, 60, 255))):          # the family, outside
            top = h * (.82 - .34 * s_)
            d.ellipse([w * x - 4, top, w * x + 4, top + 8], outline=c, width=2)
            d.line([w * x, top + 8, w * x, h * .72], fill=c, width=2)
            d.line([w * x - 5, top + 13, w * x + 5, top + 13], fill=c, width=2)
            d.line([w * x - 4, h * .82, w * x, h * .72, w * x + 4, h * .82], fill=c, width=2)
        black = (20, 18, 22, 255)                                                                 # and him
        d.ellipse([w * .77, h * .2, w * .91, h * .36], fill=black)
        d.rectangle([w * .8, h * .34, w * .88, h * .66], fill=black)
        d.line([w * .8, h * .4, w * .73, h * .7], fill=black, width=3)
        d.line([w * .88, h * .4, w * .95, h * .7], fill=black, width=3)
        d.line([w * .82, h * .66, w * .8, h * .82], fill=black, width=3)
        d.line([w * .86, h * .66, w * .89, h * .82], fill=black, width=3)
        for x in (.81, .86):
            rect(d, int(w * x), int(h * .26), int(w * x) + 2, int(h * .26) + 2, (240, 240, 240, 255))
        d.line([w * .04, h * .84, w * .96, h * .84], fill=(60, 120, 60, 255), width=2)

    m.sheet('root', -11, 0.12, -8, 22, 16, art)
    return m


def toy():
    """a little wooden horse on wheels, one wheel gone"""
    m = model('toy')
    wood, red, black = (168, 122, 72), (150, 40, 36), (34, 26, 22)

    def box(bone, x, y, z, dx, dy, dz, colour, **kw):          # lies side on, so that it reads as a horse
        m.box(bone, z, y, x, dz, dy, dx, colour, **kw)
    box('root', -2, 4, -6, 4, 5, 11, wood, noise=0.14, top=lambda d, w, h: rect(d, int(w * .35), 0, int(w * .35) + 12, h, red + (255,)))
    box('root', -1.5, 8, -8, 3, 6, 3, wood, noise=0.14)
    box('root', -1.5, 11, -11, 3, 4, 5, wood, noise=0.14,
          front=lambda d, w, h: rect(d, w // 3, 3, w // 3 + 3, 6, black + (255,)))
    for x in (-1.2, 0.2):
        box('root', x, 15, -8, 1, 2, 1, wood)
    box('root', -0.5, 9, -5, 1, 5, 4, black, noise=0.2)
    box('root', -0.5, 3, 5, 1, 5, 2, black, noise=0.2)
    for x in (-1.8, 0.8):
        for z in (-5, 3):
            box('root', x, 2, z, 1, 3, 2, wood)
    box('root', -4, 1, -7, 8, 1, 14, (110, 78, 48), noise=0.14)
    for x, z in ((-5, -6), (4, -6), (-5, 3)):
        box('root', x, 0, z, 1, 3, 3, red, noise=0.1)
    return m


def key():
    m = model('key')
    iron, rust = (104, 96, 84), (118, 70, 40, 255)
    spots = lambda d, w, h: [rect(d, x, 0, x + 2, h, rust) for x in range(3, w, 11)]
    for x, z, dx, dz in ((-4, 4, 8, 2), (-4, 10, 8, 2), (-4, 6, 2, 4), (2, 6, 2, 4)):   # the bow
        m.box('root', x, 0, z, dx, 2, dz, iron, noise=0.2)
    m.box('root', -1, 0, -11, 2, 2, 15, iron, noise=0.2, top=spots)
    m.box('root', 1, 0, -11, 4, 2, 2, iron, noise=0.2)
    m.box('root', 1, 0, -7, 3, 2, 2, iron, noise=0.2)
    m.box('root', -1.5, 0, 2, 3, 2, 1, iron, noise=0.2)
    m.sheet('root', -2, 0.1, 10, 12, 10, lambda d, w, h: (                              # its paper tag
        d.line([w * .1, h * .1, w * .45, h * .45], fill=INK, width=2),
        d.polygon([(w * .4, h * .5), (w * .6, h * .3), (w - 1, h * .68), (w * .76, h - 1)], fill=(214, 198, 156, 255)),
        rect(d, int(w * .66), int(h * .58), int(w * .72), int(h * .72), (150, 30, 28, 255))))
    return m


def boots():
    m, rng = model('boots'), random.Random(10)
    leather = (46, 32, 24)

    def mud(d, w, h):
        d.polygon([(0, h)] + [(x, h * rng.uniform(.45, .75)) for x in range(0, w + 1, 4)] + [(w, h)], fill=MUD)
        speckle_ = random.Random(w)
        for _ in range(w):
            x, y = speckle_.randrange(w), speckle_.randrange(h // 2, h)
            d.point((x, y), fill=DRY_MUD)

    for x, z in ((-7, -2), (2, 1)):
        m.box('root', x, 0, z - 3, 5, 1, 10, (26, 18, 14), noise=0.1)                      # sole
        m.box('root', x, 1, z - 3, 5, 4, 10, leather, front=mud, side=mud, back=mud, noise=0.14,
              top=lambda d, w, h: rect(d, 3, 3, w - 3, h // 3, MUD))
        m.box('root', x, 5, z + 1, 5, 8, 6, leather, front=band(0.12, 3, (96, 72, 50, 255)), noise=0.14,
              top=lambda d, w, h: rect(d, 3, 3, w - 3, h - 3, (12, 8, 6, 255)))
    return m


def cloth():
    """a strip ripped from somebody's apron, caught on a nail"""
    m, rng = model('cloth'), random.Random(11)

    def rag(d, w, h):
        brown = (128, 84, 46, 255)
        pts = [(w * .08, h * .2), (w * .5, h * .06), (w * .94, h * .26), (w * .74, h * .42), (w * .9, h * .62),
               (w * .6, h * .7), (w * .68, h * .96), (w * .42, h * .74), (w * .2, h * .92), (w * .24, h * .6),
               (w * .04, h * .52)]
        d.polygon(pts, fill=brown)
        for y in range(2, h, 4):
            for x in range(w):
                if d._image.getpixel((x, y))[3]:
                    d.point((x, y), fill=(100, 62, 34, 255))
        speckle(d, rng, w, h, (166, 118, 70, 255), 130)
        blot(d, rng, w * .58, h * .36, w * .13, BLOOD)
        for x, y, x2, y2 in ((.06, .5, 0, .58), (.68, .95, .74, 1), (.92, .26, 1, .2), (.2, .9, .14, 1)):  # loose threads
            d.line([w * x, h * y, w * x2, h * y2], fill=brown, width=1)

    m.sheet('root', -8, 0.15, -8, 16, 16, rag)
    m.box('root', -3, 0, -5, 1, 5, 1, IRON, noise=0.2)
    m.box('root', -3.5, 5, -5.5, 2, 1, 2, IRON_LIGHT, noise=0.2)
    return m


def plan():
    m, rng = model('plan'), random.Random(12)

    def draw(d, w, h):
        blue, white, red = (38, 62, 96, 255), (196, 212, 230, 255), (196, 40, 36, 255)
        d.rectangle([0, 0, w - 1, h - 1], fill=blue, outline=(24, 40, 66, 255))
        speckle(d, rng, w, h, (46, 72, 108, 255), w * h // 10)
        d.rectangle([w * .1, h * .12, w * .74, h * .84], outline=white, width=2)            # walls
        d.line([w * .44, h * .12, w * .44, h * .5], fill=white, width=2)
        d.line([w * .1, h * .5, w * .74, h * .5], fill=white, width=2)
        for x0, y0, x1, y1 in ((.22, .5, .32, .5), (.44, .26, .44, .36), (.52, .84, .62, .84)):  # doors
            d.line([w * x0, h * y0, w * x1, h * y1], fill=blue, width=2)
        d.rectangle([w * .56, h * .58, w * .68, h * .74], outline=white)                    # stairs
        for k in range(1, 4):
            d.line([w * .56, h * (.58 + k * .04), w * .68, h * (.58 + k * .04)], fill=white)
        for x0, y0, x1, y1 in ((.6, .2, .68, .32), (.68, .2, .6, .32)):                     # the hidden room
            d.line([w * x0, h * y0, w * x1, h * y1], fill=red, width=2)
        d.ellipse([w * .55, h * .16, w * .73, h * .36], outline=red, width=2)
        for k in range(6):                                                                  # notes down the side
            d.line([w * .79, h * (.16 + k * .08), w * (.92 - .03 * (k % 2)), h * (.16 + k * .08)], fill=white)

    m.sheet('root', -15, 0.12, -11, 30, 22, draw)
    for x in (-16, 14):                                                                     # stones on the corners
        m.box('root', x, 0, -12, 2, 2, 2, (116, 112, 106), noise=0.25)
    return m


def board():
    """the wall of the case: photographs, notes and red string, on two legs"""
    m, rng = model('board'), random.Random(13)
    cork, wood = (160, 118, 72), (86, 58, 36)
    red = (170, 30, 28, 255)

    def pinned(d, w, h):
        speckle_ = random.Random(3)
        for _ in range(w * h // 12):
            d.point((speckle_.randrange(w), speckle_.randrange(h)), fill=speckle_.choice(((132, 94, 56, 255), (184, 142, 94, 255))))
        def photo(x, y, skin, hair):
            d.rectangle([x, y, x + 26, y + 32], fill=(232, 228, 214, 255))
            d.rectangle([x + 3, y + 3, x + 23, y + 24], fill=(70, 74, 82, 255))
            d.rectangle([x + 9, y + 9, x + 17, y + 19], fill=skin)
            d.rectangle([x + 8, y + 7, x + 18, y + 10], fill=hair)
            d.rectangle([x + 7, y + 19, x + 19, y + 24], fill=(52, 44, 40, 255))
            d.ellipse([x + 10, y - 3, x + 16, y + 3], fill=red)
        spots = [(14, 12), (62, 8), (110, 14), (16, 66), (64, 70), (112, 64)]
        mid = (w // 2 + 4, h // 2 + 2)
        for x, y in spots:
            d.line([x + 13, y + 1, mid[0], mid[1]], fill=red, width=2)
        looks = [((188, 142, 112, 255), (80, 56, 32, 255)), ((192, 150, 124, 255), (126, 118, 112, 255)),
                 ((180, 138, 110, 255), (60, 44, 34, 255)), ((198, 154, 124, 255), (120, 58, 32, 255)),
                 ((178, 128, 100, 255), (44, 32, 26, 255)), ((194, 152, 128, 255), (168, 160, 152, 255))]
        for (x, y), (skin, hair) in zip(spots, looks):                    # the six who stayed
            photo(x, y, skin, hair)
        d.rectangle([mid[0] - 10, mid[1] - 10, mid[0] + 10, mid[1] + 10], fill=(236, 214, 110, 255))
        d.arc([mid[0] - 5, mid[1] - 7, mid[0] + 5, mid[1] + 1], 180, 90, fill=INK, width=2)   # who?
        d.line([mid[0], mid[1] + 1, mid[0], mid[1] + 3], fill=INK, width=2)
        d.rectangle([mid[0] - 1, mid[1] + 6, mid[0] + 1, mid[1] + 8], fill=INK)
        for x, y in ((w - 40, 24), (w - 36, 70)):
            d.rectangle([x, y, x + 28, y + 24], fill=(224, 212, 176, 255))
            for k in range(4):
                d.line([x + 3, y + 5 + k * 5, x + 24 - (k % 2) * 7, y + 5 + k * 5], fill=INK)

    m.box('root', -23, 20, -1, 46, 30, 2, cork, front=pinned, noise=0.06)
    for y in (18, 50):
        m.box('root', -25, y, -2, 50, 2, 4, wood, noise=0.16)
    for x in (-25, 23):
        m.box('root', x, 20, -2, 2, 30, 4, wood, noise=0.16)
        m.box('root', x, 0, -1, 2, 18, 2, wood, noise=0.16)
        m.box('root', x - 1, 0, -6, 4, 2, 12, wood, noise=0.16)
    return m


ALL = [footprint, blood, handprint, fingerprint, hammer, knife, pages, letter, diary, drawing, toy, key, boots,
       cloth, plan, board]

if __name__ == '__main__':
    for make in ALL:
        m = make()
        export(m, {})
        print(f'{m.name:16s} boxes {len(m.bones[0]["boxes"])}')

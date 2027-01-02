"""The agent's kit: items held in the hand. Writes vanilla item models (cuboids, 16 units to a block),
one painted texture for each, and their names. South (+z) is the face the holder sees."""
import json, os, random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'src/main/resources/assets/extravillager')
SIZE = 512          # texture side in pixels
PX = 8              # pixels to one model unit

INK = (40, 30, 24, 255)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (c[3] if len(c) > 3 else 255,)


def rect(d, x0, y0, x1, y1, c):
    d.rectangle([x0, y0, max(x0, x1 - 1), max(y0, y1 - 1)], fill=c)


class Item:
    def __init__(self, name, title):
        self.name, self.title = name, title
        self.img = Image.new('RGBA', (SIZE, SIZE))
        self.elements = []
        self.x = self.y = self.h = 0
        self.rng = random.Random(name)

    def box(self, x0, y0, z0, x1, y1, z1, colour, noise=0.07, edge=0.82, **paint):
        """paint: face name (north, south, east, west, up, down) -> function(draw, w, h)"""
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        faces = {}
        for face, (w, h), tint in (('north', (dx, dy), 0.9), ('south', (dx, dy), 1.0), ('east', (dz, dy), 0.86),
                                   ('west', (dz, dy), 0.86), ('up', (dx, dz), 1.14), ('down', (dx, dz), 0.66)):
            pw, ph = max(1, round(w * PX)), max(1, round(h * PX))
            if self.x + pw > SIZE:
                self.x, self.y, self.h = 0, self.y + self.h, 0
            assert self.y + ph <= SIZE, self.name + ' texture is full'
            tile = Image.new('RGBA', (pw, ph))
            px = tile.load()
            for j in range(ph):
                for i in range(pw):
                    f = tint * (1 + self.rng.uniform(-noise, noise))
                    if (i == 0 or j == 0 or i == pw - 1 or j == ph - 1) and pw > 3 and ph > 3:
                        f *= edge
                    px[i, j] = shade(colour, f)
            if face in paint:
                paint[face](ImageDraw.Draw(tile), pw, ph)
            self.img.paste(tile, (self.x, self.y))
            u = 16 / SIZE
            faces[face] = dict(texture='#t', uv=[self.x * u, self.y * u, (self.x + pw) * u, (self.y + ph) * u])
            self.x += pw
            self.h = max(self.h, ph)
        self.elements.append({'from': [x0, y0, z0], 'to': [x1, y1, z1], 'faces': faces})

    def save(self, gui=(20, -30, 0), gui_scale=1.0, first=(0, -8, 0), first_move=(0, 3.5, 0), first_scale=0.75):
        def view(rotation, translation, scale):
            return dict(rotation=list(rotation), translation=list(translation), scale=[scale] * 3)
        display = {
            'gui': view(gui, (0, 0, 0), gui_scale),
            'ground': view((0, 0, 0), (0, 3, 0), 0.5),
            'fixed': view((0, 180, 0), (0, 0, 0), 1.0),
            'thirdperson_righthand': view((0, 180, 0), (0, 3, 0.5), 0.55),
            'thirdperson_lefthand': view((0, 180, 0), (0, 3, 0.5), 0.55),
            # in from the corner of the screen and a size down, so the whole thing is in view
            'firstperson_righthand': view(first, (first_move[0] - 2.5, first_move[1] + 1.5, first_move[2]), first_scale * 0.72),
            'firstperson_lefthand': view(first, (first_move[0] - 2.5, first_move[1] + 1.5, first_move[2]), first_scale * 0.72),
        }
        for sub in ('items', 'models/item', 'textures/item', 'lang'):
            os.makedirs(f'{ASSETS}/{sub}', exist_ok=True)
        self.img.save(f'{ASSETS}/textures/item/{self.name}.png')
        json.dump({'textures': {'t': f'extravillager:item/{self.name}', 'particle': f'extravillager:item/{self.name}'},
                   'gui_light': 'front', 'elements': self.elements, 'display': display},
                  open(f'{ASSETS}/models/item/{self.name}.json', 'w'), separators=(',', ':'))
        json.dump({'model': {'type': 'minecraft:model', 'model': f'extravillager:item/{self.name}'}},
                  open(f'{ASSETS}/items/{self.name}.json', 'w'))


def phone():
    it = Item('phone', "Agent's Phone")
    body = (34, 36, 42)

    def screen(d, w, h):
        rect(d, 2, 2, w - 2, h - 2, (16, 30, 44, 255))
        rect(d, 2, 2, w - 2, 7, (44, 78, 104, 255))                       # status bar
        for k in range(3):
            rect(d, w - 12 + k * 3, 5 - k, w - 10 + k * 3, 6, (220, 235, 245, 255))
        rect(d, 5, 11, w - 12, 23, (70, 96, 120, 255))                    # the team's messages
        rect(d, 11, 27, w - 5, 37, (52, 120, 86, 255))
        rect(d, 5, 41, w - 10, 55, (70, 96, 120, 255))
        for x0, y0, x1 in ((8, 14, w - 18), (8, 18, w - 24), (14, 30, w - 10), (8, 44, w - 14), (8, 48, w - 20)):
            rect(d, x0, y0, x1, y0 + 2, (215, 228, 236, 255))
        rect(d, 5, h - 15, w - 5, h - 6, (150, 40, 40, 255))              # call button
        rect(d, w // 2 - 7, h - 12, w // 2 + 7, h - 9, (245, 225, 225, 255))

    def rear(d, w, h):
        d.ellipse([w - 17, 5, w - 5, 17], fill=(12, 12, 16, 255), outline=(120, 124, 132, 255))
        d.ellipse([w - 13, 9, w - 9, 13], fill=(60, 90, 140, 255))
        rect(d, 5, 7, 10, 10, (240, 230, 190, 255))

    it.box(4.5, 2, 7.5, 11.5, 14, 8.5, body, south=screen, north=rear)
    it.box(11.5, 9, 7.75, 11.8, 12, 8.25, (90, 94, 104))
    it.box(5.2, 14, 7.6, 6.4, 15.4, 8.2, (28, 28, 32))                     # stubby aerial
    it.save(gui=(10, -20, 0), gui_scale=1.1)
    return it


def camera():
    it = Item('camera', 'Evidence Camera')
    black, silver = (36, 34, 34), (168, 168, 172)

    def leather(d, w, h):
        rng = random.Random(w * h)
        for _ in range(w * h // 5):
            d.point((rng.randrange(w), rng.randrange(h)), fill=(22, 20, 20, 255))

    def back(d, w, h):
        leather(d, w, h)
        rect(d, 10, 8, w - 26, h - 8, (20, 34, 46, 255))                  # small screen
        rect(d, 13, 11, w - 29, h - 11, (74, 100, 104, 255))
        for y in (10, 20, 30):
            d.ellipse([w - 17, y, w - 10, y + 7], fill=(180, 180, 184, 255))

    it.box(2, 4, 6.5, 14, 11, 9.5, black, south=back, north=leather)
    it.box(2, 11, 6.5, 14, 12.5, 9.5, silver, noise=0.04)                  # top plate
    it.box(6, 12.5, 7, 10, 14.5, 9, black)                                 # viewfinder
    it.box(10.8, 12.5, 7.4, 12.6, 13.4, 8.6, (160, 40, 36))                # shutter button
    it.box(3, 12.5, 7.2, 4.8, 13.6, 8.8, silver)
    it.box(5, 4.5, 4.5, 11, 10.5, 6.5, (50, 50, 54))                       # lens barrel
    it.box(5.5, 5, 3, 10.5, 10, 4.5, black,
           north=lambda d, w, h: (d.ellipse([3, 3, w - 4, h - 4], fill=(24, 40, 70, 255), outline=(150, 150, 156, 255), width=2),
                                  d.ellipse([10, 10, 17, 17], fill=(150, 190, 235, 255))))
    it.save(gui=(15, -35, 0), gui_scale=1.05, first_move=(0, 3, 0), first_scale=0.65)
    return it


def magnifier():
    it = Item('magnifier', 'Magnifying Glass')
    brass, wood = (190, 150, 70), (92, 58, 34)
    for x0, y0, x1, y1 in ((5, 14, 11, 15), (5, 7, 11, 8), (3, 9, 4, 13), (12, 9, 13, 13),
                           (4, 13, 5, 14), (11, 13, 12, 14), (4, 8, 5, 9), (11, 8, 12, 9)):
        it.box(x0, y0, 7.4, x1, y1, 8.6, brass, noise=0.1)
    glass = (170, 208, 230, 70)
    shine = lambda d, w, h: d.line([w * .18, h * .55, w * .5, h * .16], fill=(255, 255, 255, 170), width=3)
    for x0, y0, x1, y1 in ((5, 8, 11, 14), (4, 9, 5, 13), (11, 9, 12, 13)):
        it.box(x0, y0, 7.9, x1, y1, 8.1, glass, noise=0.0, edge=1.0, **({'south': shine} if x1 - x0 == 6 else {}))
    it.box(7.2, 5.5, 7.4, 8.8, 7, 8.6, brass)
    it.box(6.9, -0.5, 7.2, 9.1, 5.5, 8.8, wood, noise=0.14,
           south=lambda d, w, h: [rect(d, 0, y, w, y + 2, (60, 36, 20, 255)) for y in (10, 24, 36)])
    it.save(gui=(0, 0, -40), gui_scale=1.05, first=(0, -12, 12), first_move=(0, 4, 0), first_scale=0.72)
    return it


def fingerprint_kit():
    it = Item('fingerprint_kit', 'Fingerprint Kit')
    tin, lining = (74, 84, 72), (112, 34, 34)

    def label(d, w, h):
        rect(d, 14, 5, w - 14, h - 4, (214, 200, 160, 255))
        for k in range(4):
            d.arc([w // 2 - 3 - k * 2, h // 2 - 2 - k * 2, w // 2 + 3 + k * 2, h // 2 + 4 + k * 2], 190, 350, fill=INK)

    it.box(2, 3, 5, 14, 5.5, 11, tin, south=label)                          # the open tin
    it.box(2.4, 5.5, 5.4, 13.6, 5.8, 10.6, lining, noise=0.12)
    it.box(2, 5.5, 4.2, 14, 12.5, 5, tin)                                   # lid, standing open
    it.box(2.5, 6, 5, 13.5, 12, 5.2, lining,
           south=lambda d, w, h: [rect(d, 8, y, w - 8, y + 2, (170, 132, 90, 255)) for y in (12, 34)])
    it.box(3, 5.8, 6, 6, 8.3, 9, (30, 30, 34))                              # powder pot
    it.box(3.3, 8.3, 6.3, 5.7, 8.8, 8.7, (168, 168, 172))
    it.box(7, 5.8, 8.6, 12.6, 6.6, 9.4, (150, 104, 60))                     # brush
    it.box(12.6, 5.8, 8.3, 14.2, 6.9, 9.7, (36, 34, 34), noise=0.3)
    it.box(7.2, 5.8, 6, 12.8, 6.4, 7.8, (226, 222, 208),                    # lifting cards
           up=lambda d, w, h: [d.arc([w // 2 - k * 3 - 2, h // 2 - k * 2 - 1, w // 2 + k * 3 + 2, h // 2 + k * 2 + 1], 0, 320, fill=INK)
                               for k in range(3)])
    it.save(gui=(35, -30, 0), gui_scale=1.0, first=(18, -15, 0), first_move=(0, 2.5, 0), first_scale=0.62)
    return it


def uv_torch():
    it = Item('uv_torch', 'UV Torch')
    body, grip, violet = (52, 54, 62), (28, 28, 32), (150, 90, 255)
    ridges = lambda d, w, h: [rect(d, x, 0, x + 3, h, (14, 14, 16, 255)) for x in range(4, w, 9)]
    it.box(6.5, 6, 6, 9.5, 9, 15, body, noise=0.05)
    it.box(6.3, 5.8, 9, 9.7, 9.2, 13.5, grip, east=ridges, west=ridges)
    it.box(5.8, 5.3, 2.5, 10.2, 9.7, 6, (78, 80, 90))                       # head
    it.box(6.6, 6.1, 2.2, 9.4, 8.9, 2.5, violet, noise=0.04, edge=1.0,
           north=lambda d, w, h: d.ellipse([6, 6, w - 7, h - 7], fill=(232, 214, 255, 255)))
    it.box(7.3, 9.2, 10, 8.7, 9.7, 11.5, violet)                            # switch
    it.box(6.9, 6.4, 15, 9.1, 8.6, 16, grip)
    it.save(gui=(25, 50, 0), gui_scale=1.05, first=(8, 12, 0), first_move=(0, 3, 0), first_scale=0.75)
    return it


def notebook():
    it = Item('notebook', 'Case Notebook')
    leather, page = (58, 38, 30), (220, 206, 170)

    def cover(d, w, h):
        d.rectangle([4, 4, w - 5, h - 5], outline=(150, 110, 70, 255))
        rect(d, 14, 14, w - 14, 30, (214, 198, 156, 255))                  # label
        for y in (18, 23):
            rect(d, 18, y, w - 18, y + 2, INK)
        d.ellipse([w // 2 - 9, h // 2, w // 2 + 9, h // 2 + 18], outline=(170, 130, 70, 255), width=2)

    lines = lambda d, w, h: [rect(d, 0, y, w, y + 1, (160, 144, 108, 255)) for y in range(2, h, 3)]
    it.box(3, 2, 8.6, 12, 14, 9.2, leather, noise=0.12, south=cover)
    it.box(3.3, 2.3, 7, 11.7, 13.7, 8.6, page, noise=0.04, east=lines, west=lines)
    it.box(3, 2, 6.4, 12, 14, 7, leather, noise=0.12)
    it.box(3, 2, 7, 3.4, 14, 8.6, leather, noise=0.12)
    it.box(9.6, 2, 9.2, 10.6, 14, 9.4, (130, 30, 28))                       # elastic band
    it.box(12.4, 3, 7.6, 13.4, 13, 8.6, (40, 60, 110))                      # pen
    it.box(12.6, 1.6, 7.8, 13.2, 3, 8.4, (190, 190, 196))
    it.box(12.5, 13, 7.7, 13.3, 14.4, 8.5, (196, 160, 82))
    it.save(gui=(10, -25, 0), gui_scale=1.05)
    return it


ALL = [phone, camera, magnifier, fingerprint_kit, uv_torch, notebook]

if __name__ == '__main__':
    names = {}
    for make in ALL:
        it = make()
        names['item.extravillager.' + it.name] = it.title
        print(f'{it.name:18s} elements {len(it.elements)}')
    json.dump(names, open(f'{ASSETS}/lang/en_us.json', 'w'), indent=1)

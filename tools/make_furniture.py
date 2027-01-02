"""Furniture for the hotel: block models (16 units to a block, front faces north), painted textures,
blockstates, item definitions, loot tables and names."""
import json, math, os, random

from PIL import Image, ImageDraw

import make_gear
from make_gear import ASSETS, INK, Item, rect

DATA = os.path.join(ASSETS, '..', '..', 'data/extravillager')
make_gear.SIZE, make_gear.PX = 512, 4

WOOD, DARK, LIGHT = (104, 68, 42), (66, 42, 28), (140, 98, 60)
BRASS = (190, 152, 74)
LINEN, RED = (208, 200, 180), (112, 30, 32)


def grain(vertical=False, gap=14):
    """plank seams and a little figure"""
    def paint(d, w, h):
        rng = random.Random(w * 31 + h)
        for a in range(gap, w if vertical else h, gap):
            line = [a, 0, a, h] if vertical else [0, a, w, a]
            d.line(line, fill=(52, 32, 20, 255))
        for _ in range(w * h // 70):
            x, y, n = rng.randrange(w), rng.randrange(h), rng.randrange(3, 9)
            d.line([x, y, x, y + n] if vertical else [x, y, x + n, y], fill=(86, 54, 32, 255))
    return paint


def planks(it, x0, y0, z0, x1, y1, z1, colour=WOOD, vertical=False, **paint):
    faces = {f: grain(vertical) for f in ('north', 'south', 'east', 'west', 'up')}
    faces.update(paint)
    it.box(x0, y0, z0, x1, y1, z1, colour, noise=0.08, **faces)


def bed():
    it = Item('hotel_bed', 'Hotel Bed')
    for x in (0, 14):                                             # posts
        planks(it, x, 0, 0, x + 2, 9, 2, DARK, True)
        planks(it, x, 0, 30, x + 2, 16, 32, DARK, True)
    planks(it, 1, 3, 1, 15, 6, 31, DARK)
    planks(it, 2, 6, 30.5, 14, 14, 31.5)                           # headboard
    planks(it, 2, 5, 0.5, 14, 8, 1.5)                              # footboard
    it.box(1.5, 6, 1.5, 14.5, 8.5, 30.5, LINEN, noise=0.05)        # mattress
    def blanket(d, w, h):
        for y in range(6, h, 16):
            rect(d, 0, y, w, y + 2, (150, 52, 48, 255))
    it.box(1.2, 6.5, 1.3, 14.8, 9.4, 21, RED, noise=0.08, up=blanket)
    it.box(1.2, 9.4, 18.5, 14.8, 9.8, 22, LINEN, noise=0.04)       # turned-down sheet
    it.box(3, 8.5, 23.5, 13, 11, 29.5, (226, 220, 204), noise=0.05)
    return it


def table():
    it = Item('room_table', 'Room Table')
    planks(it, 0, 14, 0, 16, 16, 16)
    planks(it, 2, 11.5, 2, 14, 14, 14, DARK,
           north=lambda d, w, h: (grain()(d, w, h), d.ellipse([w // 2 - 3, 2, w // 2 + 3, 8], fill=BRASS + (255,))))
    for x in (1, 13):
        for z in (1, 13):
            planks(it, x, 0, z, x + 2, 14, z + 2, DARK, True)
    return it


def chair():
    it = Item('room_chair', 'Chair')
    for x in (3, 11):
        planks(it, x, 0, 3, x + 2, 7, 5, DARK, True)
        planks(it, x, 0, 11, x + 2, 18, 13, DARK, True)
    planks(it, 3, 7, 3, 13, 8.5, 13)
    it.box(4, 8.5, 4, 12, 9.2, 11, RED, noise=0.12)
    planks(it, 5, 15, 11.4, 11, 17.5, 12.6)
    planks(it, 5, 11.5, 11.4, 11, 13, 12.6)
    return it


def wardrobe():
    it = Item('wardrobe', 'Wardrobe')

    def doors(d, w, h):
        grain(True)(d, w, h)
        d.line([w // 2, 0, w // 2, h], fill=(20, 12, 8, 255), width=2)
        for x0 in (3, w // 2 + 3):
            d.rectangle([x0, 5, x0 + w // 2 - 7, h * 5 // 11], outline=(44, 26, 16, 255), width=2)
            d.rectangle([x0, h * 5 // 11 + 5, x0 + w // 2 - 7, h - 6], outline=(44, 26, 16, 255), width=2)
        for x in (w // 2 - 5, w // 2 + 3):
            rect(d, x, h // 2 - 4, x + 3, h // 2 + 4, BRASS + (255,))

    planks(it, 0.5, 2, 3, 15.5, 30, 16, WOOD, True, north=doors)
    planks(it, 0, 30, 2, 16, 32, 16, DARK)
    for x in (0.5, 13.5):
        for z in (3, 14):
            planks(it, x, 0, z, x + 2, 2, z + 2, DARK, True)
    return it


def lamp(lit):
    it = Item('table_lamp' if lit else 'table_lamp_off', 'Lamp')
    it.box(5, 0, 5, 11, 1.5, 11, BRASS, noise=0.1)
    it.box(7, 1.5, 7, 9, 8, 9, BRASS, noise=0.1)
    shade = (246, 206, 128) if lit else (140, 118, 88)
    glow = lambda d, w, h: [rect(d, x, 0, x + 1, h, (214, 150, 70, 255) if lit else (106, 88, 66, 255)) for x in range(3, w, 6)]
    it.box(4, 8, 4, 12, 10, 12, shade, noise=0.05, north=glow, south=glow, east=glow, west=glow)
    it.box(5, 10, 5, 11, 13.5, 11, shade, noise=0.05, north=glow, south=glow, east=glow, west=glow)
    it.box(7.5, 13.5, 7.5, 8.5, 15, 8.5, BRASS)
    return it


def window():
    it = Item('hotel_window', 'Window')
    for x0, y0, x1, y1 in ((0, 0, 16, 2), (0, 14, 16, 16), (0, 2, 2, 14), (14, 2, 16, 14)):
        planks(it, x0, y0, 6, x1, y1, 10, DARK, x1 - x0 < 3)
    planks(it, 7.4, 2, 7.2, 8.6, 14, 8.8, DARK, True)
    planks(it, 2, 7.4, 7.2, 14, 8.6, 8.8, DARK)
    shine = lambda d, w, h: [d.line([8, h * .6, w * .4, 8], fill=(230, 244, 255, 120), width=3),
                             d.line([w * .6, h - 8, w - 8, h * .55], fill=(230, 244, 255, 100), width=2)]
    it.box(2, 2, 7.9, 14, 14, 8.1, (96, 130, 170, 70), noise=0.0, edge=1.0, north=shine, south=shine)
    planks(it, 0, 0, 4, 16, 1, 6)                                  # sill
    return it


def wall_clock():
    it = Item('wall_clock', 'Wall Clock')

    def dial(d, w, h):
        d.ellipse([1, 1, w - 2, h - 2], fill=(226, 218, 194, 255), outline=(120, 92, 44, 255), width=2)
        cx, cy = w / 2, h / 2
        for k in range(12):
            a = k * math.pi / 6
            d.line([cx + math.sin(a) * w * .34, cy - math.cos(a) * h * .34,
                    cx + math.sin(a) * w * .42, cy - math.cos(a) * h * .42], fill=INK)
        d.line([cx, cy, cx - w * .2, cy - h * .12], fill=(20, 14, 12, 255), width=2)       # stopped near ten
        d.line([cx, cy, cx + w * .02, cy - h * .36], fill=(20, 14, 12, 255), width=1)

    planks(it, 2, 3, 14, 14, 15, 16, DARK)
    it.box(3, 4, 13.6, 13, 14, 14, (220, 212, 190), noise=0.02, edge=1.0, north=dial)
    planks(it, 5, -3, 14.5, 11, 3, 16, DARK, True)
    it.box(7.6, -1.5, 14, 8.4, 3, 14.5, BRASS)
    it.box(6.5, -2.5, 13.8, 9.5, 0, 14.4, BRASS, noise=0.1)        # pendulum
    return it


def desk(extras):
    it = Item('reception_desk_bell' if extras else 'reception_desk', 'Reception Desk' + (' with Bell' if extras else ''))

    def panel(d, w, h):
        grain(True)(d, w, h)
        d.rectangle([7, 7, w - 8, h - 8], outline=(40, 24, 14, 255), width=3)
        d.rectangle([12, 12, w - 13, h - 13], outline=(150, 108, 66, 255))

    planks(it, 0, 0, 3, 16, 14, 13, WOOD, True, north=panel)
    planks(it, 0, 14, 1, 16, 16, 15, DARK)
    planks(it, 0, 0, 2, 16, 2, 3, DARK)
    if extras:
        def pages(d, w, h):
            d.line([w // 2, 0, w // 2, h], fill=(120, 100, 70, 255), width=2)
            for y in range(4, h - 2, 4):
                d.line([3, y, w // 2 - 4, y], fill=INK)
                d.line([w // 2 + 4, y, w - 4 - (y % 9), y], fill=INK)
        it.box(1.5, 16, 3.5, 10.5, 16.6, 10.5, (86, 30, 28))       # the guest book
        it.box(2, 16.6, 4, 10, 17.2, 10, (222, 210, 176), noise=0.03, up=pages)
        it.box(11.5, 16, 4, 15, 16.6, 7.5, DARK)                   # the bell
        it.box(11.9, 16.6, 4.4, 14.6, 18, 7.1, BRASS, noise=0.08)
        it.box(12.9, 18, 5.4, 13.6, 19, 6.1, BRASS)
    return it


def key_rack():
    it = Item('key_rack', 'Key Rack')
    planks(it, 1, 3, 14.5, 15, 14, 16, DARK)
    for row, y in enumerate((11, 6)):
        for k in range(4):
            x = 2.5 + k * 3.2
            it.box(x + 0.4, y + 1.2, 13.6, x + 1, y + 1.8, 14.5, BRASS)
            if (row, k) == (1, 2):                                 # one room's key is gone
                continue
            it.box(x, y - 1, 13.8, x + 1.8, y + 1.2, 14.2, (168, 140, 80), noise=0.2,
                   north=lambda d, w, h: rect(d, 2, 2, w - 2, h - 2, (60, 40, 26, 255)))
            it.box(x + 0.6, y - 3, 13.8, x + 1.2, y - 1, 14.2, (168, 140, 80), noise=0.2)
    return it


def save_block(it):
    for sub in ('models/block', 'textures/block', 'items'):
        os.makedirs(f'{ASSETS}/{sub}', exist_ok=True)
    it.img.save(f'{ASSETS}/textures/block/{it.name}.png')
    tex = f'extravillager:block/{it.name}'
    json.dump({'parent': 'minecraft:block/block', 'textures': {'t': tex, 'particle': tex}, 'elements': it.elements},
              open(f'{ASSETS}/models/block/{it.name}.json', 'w'), separators=(',', ':'))


def item_of(name, model):
    json.dump({'model': {'type': 'minecraft:model', 'model': model}}, open(f'{ASSETS}/items/{name}.json', 'w'))


def state(name, variants):
    os.makedirs(f'{ASSETS}/blockstates', exist_ok=True)
    json.dump({'variants': variants}, open(f'{ASSETS}/blockstates/{name}.json', 'w'), indent=1)


def turned(model, y):
    v = {'model': model}
    if y % 360:
        v['y'] = y % 360
    return v


FACINGS = (('north', 0), ('east', 90), ('south', 180), ('west', 270))


def loot(name, half=False):
    os.makedirs(f'{DATA}/loot_table/blocks', exist_ok=True)
    pool = {'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': f'extravillager:{name}'}]}
    if half:
        pool['conditions'] = [{'condition': 'minecraft:block_state_property', 'block': f'extravillager:{name}',
                               'properties': {'half': 'lower'}}]
    json.dump({'type': 'minecraft:block', 'pools': [pool]}, open(f'{DATA}/loot_table/blocks/{name}.json', 'w'))


def door():
    """vanilla's door shapes wearing our own paint"""
    rng = random.Random('door')
    for sub in ('textures/block', 'textures/item', 'models/block', 'models/item'):
        os.makedirs(f'{ASSETS}/{sub}', exist_ok=True)
    whole = Image.new('RGBA', (32, 64))
    d = ImageDraw.Draw(whole)
    for y in range(64):
        for x in range(32):
            f = 1 + rng.uniform(-.09, .09) - (.1 if x % 8 == 0 else 0)
            whole.putpixel((x, y), make_gear.shade((96, 60, 38), f))
    for y0, y1 in ((5, 27), (34, 59)):
        d.rectangle([5, y0, 26, y1], outline=(46, 28, 18, 255), width=2)
        d.rectangle([8, y0 + 3, 23, y1 - 3], outline=(134, 94, 58, 255))
    d.ellipse([13, 11, 18, 16], fill=BRASS + (255,))                  # room number plate
    d.line([16, 12, 16, 15], fill=INK)
    d.rectangle([23, 31, 27, 38], fill=(120, 96, 48, 255))            # lock plate
    d.ellipse([23, 30, 27, 34], fill=BRASS + (255,))
    d.line([25, 35, 25, 37], fill=(20, 12, 8, 255))
    d.rectangle([0, 0, 31, 63], outline=(52, 32, 20, 255))
    whole.crop((0, 0, 32, 32)).save(f'{ASSETS}/textures/block/hotel_door_top.png')
    whole.crop((0, 32, 32, 64)).save(f'{ASSETS}/textures/block/hotel_door_bottom.png')
    icon = Image.new('RGBA', (64, 64))
    icon.paste(whole, (16, 0))
    icon.save(f'{ASSETS}/textures/item/hotel_door.png')
    textures = {'top': 'extravillager:block/hotel_door_top', 'bottom': 'extravillager:block/hotel_door_bottom'}
    for half in ('bottom', 'top'):
        for hinge in ('left', 'right'):
            for opened in ('', '_open'):
                m = f'door_{half}_{hinge}{opened}'
                json.dump({'parent': f'minecraft:block/{m}', 'textures': textures},
                          open(f'{ASSETS}/models/block/hotel_{m}.json', 'w'))
    json.dump({'parent': 'minecraft:item/generated', 'textures': {'layer0': 'extravillager:item/hotel_door'}},
              open(f'{ASSETS}/models/item/hotel_door.json', 'w'))
    item_of('hotel_door', 'extravillager:item/hotel_door')
    variants = {}
    for facing, y in (('east', 0), ('south', 90), ('west', 180), ('north', 270)):
        for half, part in (('lower', 'bottom'), ('upper', 'top')):
            for hinge in ('left', 'right'):
                for opened in (False, True):
                    turn = y + ((90 if hinge == 'left' else 270) if opened else 0)
                    model = f'extravillager:block/hotel_door_{part}_{hinge}{"_open" if opened else ""}'
                    variants[f'facing={facing},half={half},hinge={hinge},open={str(opened).lower()}'] = turned(model, turn)
    state('hotel_door', variants)
    loot('hotel_door', half=True)


if __name__ == '__main__':
    names = json.load(open(f'{ASSETS}/lang/en_us.json'))
    empty = f'{ASSETS}/models/block/empty.json'

    def block(it, half=False, single=True):
        save_block(it)
        names['block.extravillager.' + it.name] = it.title
        if single:
            model = f'extravillager:block/{it.name}'
            variants = {}
            for facing, y in FACINGS:
                if half:                                       # one half draws it all, the other nothing
                    variants[f'facing={facing},half=lower'] = turned(model, y)
                    variants[f'facing={facing},half=upper'] = {'model': 'extravillager:block/empty'}
                else:
                    variants[f'facing={facing}'] = turned(model, y)
            state(it.name, variants)
            item_of(it.name, model)
            loot(it.name, half)
        print(f'{it.name:22s} elements {len(it.elements)}')

    block(bed(), half=True)
    block(wardrobe(), half=True)
    for it in (table(), chair(), window(), wall_clock(), desk(False), desk(True), key_rack()):
        block(it)
    json.dump({'textures': {'particle': 'extravillager:block/wardrobe'}}, open(empty, 'w'))
    on, off = lamp(True), lamp(False)
    block(on, single=False)
    save_block(off)
    state('table_lamp', {f'facing={f},lit={str(lit).lower()}': turned(f'extravillager:block/table_lamp{"" if lit else "_off"}', y)
                         for f, y in FACINGS for lit in (True, False)})
    item_of('table_lamp', 'extravillager:block/table_lamp')
    loot('table_lamp')
    door()
    names['block.extravillager.hotel_door'] = 'Hotel Room Door'
    json.dump(names, open(f'{ASSETS}/lang/en_us.json', 'w'), indent=1)

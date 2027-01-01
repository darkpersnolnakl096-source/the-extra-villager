"""The trailer's closing card: red horror lettering that moves, with its own sound.
usage: make_endcard.py title_font.ttf text_font.ttf out.mp4   (fonts: Nosifer, Creepster; both OFL)"""
import os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sounds as snd

W, H, FPS, LENGTH = 1920, 1080, 30, 11.0
title_font, text_font, out = sys.argv[1:]
rng = np.random.default_rng(13)


def words(text, path, width):
    """a mask of one line, as wide as asked"""
    size = 200
    box = ImageFont.truetype(path, size).getbbox(text)
    size = int(size * width / (box[2] - box[0]))
    font = ImageFont.truetype(path, size)
    box = font.getbbox(text)
    img = Image.new('L', (box[2] - box[0] + 40, box[3] - box[1] + 40))
    ImageDraw.Draw(img).text((20 - box[0], 20 - box[1]), text, font=font, fill=255)
    return img


def bloodied(mask):
    """red that darkens downwards, with a blotched surface"""
    w, h = mask.size
    top, bottom = np.array([255, 34, 22]), np.array([150, 0, 6])
    k = np.linspace(0, 1, h)[:, None, None]
    colour = top * (1 - k) + bottom * k
    blot = Image.fromarray((rng.random((h // 7 + 1, w // 7 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    colour = colour * (0.86 + 0.28 * np.asarray(blot)[:, :, None] / 255)
    return Image.fromarray(colour.clip(0, 255).astype(np.uint8))


line1 = words('A NEW UPCOMING MOD', text_font, 1250)
line3 = words('STAY TUNED', text_font, 1000)
name = [words('THE EXTRA', title_font, 1250), words('VILLAGER', title_font, 1500)]
paint = {id(m): bloodied(m) for m in (line1, line3, *name)}


def drips_under(mask, count):
    """places along the lower edge of the letters from which a drop can run"""
    a = np.asarray(mask) > 128
    found = []
    for x in rng.permutation(np.arange(30, mask.width - 30)):
        ys = np.nonzero(a[:, x])[0]
        if len(ys) and ys.max() > mask.height * 0.6 and all(abs(x - o[0]) > 70 for o in found):
            found.append((int(x), int(ys.max()), rng.uniform(40, 150), rng.uniform(0.0, 1.2), int(rng.integers(5, 11))))
        if len(found) == count:
            break
    return found


drips = drips_under(name[1], 12)


def put(frame, mask, cx, cy, scale=1.0, alpha=1.0, glow=1.0):
    if alpha <= 0:
        return
    size = (max(1, int(mask.width * scale)), max(1, int(mask.height * scale)))
    m = mask.resize(size, Image.BILINEAR)
    c = paint.get(id(mask))
    c = c.resize(size) if c else bloodied(m)
    at = (int(cx - size[0] / 2), int(cy - size[1] / 2))
    halo = Image.new('L', (W, H))
    halo.paste(m, at)
    halo = halo.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR)
    halo = halo.point(lambda v: int(min(255, v * 0.85 * glow * alpha)))
    frame.paste(ImageChops.add(frame, Image.composite(Image.new('RGB', (W, H), (150, 0, 0)), Image.new('RGB', (W, H)), halo)))
    # a black rim keeps the letters sharp against their own glow
    edge = m.filter(ImageFilter.MaxFilter(7))
    frame.paste((0, 0, 0), at, edge.point(lambda v: int(v * 0.85 * alpha)))
    frame.paste(c, at, m.point(lambda v: int(v * alpha)))


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def flicker(t):
    """a failing lamp: mostly on, with a few drop-outs while it catches"""
    if t < 0.9:
        return 0.15 if int(t * 23) % 5 in (1, 3) and t > 0.08 else min(1.0, t * 2.2)
    return 0.55 if int(t * 30) % 47 == 0 else 1.0


def card(t):
    frame = Image.new('RGB', (W, H), (0, 0, 0))
    beat = max(0.0, 1 - ((t - 8.0) % 1.0) * 4) if t >= 8.0 else 0.0
    if 0.3 <= t < 3.2:
        k = t - 0.3
        put(frame, line1, W / 2, H / 2, 0.94 + 0.03 * k, flicker(k) * min(1.0, (3.2 - t) / 0.35))
    if 3.4 <= t < 7.7:
        k = t - 3.4
        slam = 1 + 0.55 * (1 - ease(k / 0.28))
        shake = 26 * max(0.0, 1 - k / 0.7)
        dx, dy = rng.uniform(-shake, shake), rng.uniform(-shake, shake)
        alpha = min(1.0, k / 0.08) * min(1.0, (7.7 - t) / 0.3)
        glow = 1.0 + 0.9 * max(0.0, 1 - k) + 0.25 * np.sin(k * 5)
        scale = slam * (1 + 0.012 * k)
        put(frame, name[0], W / 2 + dx, H * 0.37 + dy, scale, alpha, glow)
        put(frame, name[1], W / 2 + dx, H * 0.62 + dy, scale, alpha, glow)
        d = ImageDraw.Draw(frame)
        for x, y, length, wait, width in drips:
            run = length * ease((k - 0.35 - wait) / 2.4)
            if run < 2:
                continue
            px = W / 2 + dx + (x - name[1].width / 2) * scale
            py = H * 0.62 + dy + (y - name[1].height / 2) * scale - 4
            colour = (int(132 * alpha), 0, int(5 * alpha))
            d.rounded_rectangle([px - width / 2, py, px + width / 2, py + run], radius=width / 2, fill=colour)
            d.ellipse([px - width * 0.8, py + run - width, px + width * 0.8, py + run + width * 0.9], fill=colour)
    if t >= 8.0:
        k = t - 8.0
        put(frame, line3, W / 2, H / 2, 1.0 + 0.07 * beat + 0.012 * k, flicker(k) * min(1.0, (LENGTH - t) / 0.7), 0.8 + beat)
    a = np.asarray(frame).astype(np.int16)
    # torn picture at the cuts
    if 3.05 < t < 3.45 or 7.65 < t < 8.05:
        for _ in range(14):
            y, h = int(rng.integers(0, H - 90)), int(rng.integers(6, 90))
            a[y:y + h] = np.roll(a[y:y + h], int(rng.integers(-130, 130)), axis=1)
        a[:, :, 0] = np.roll(a[:, :, 0], 18, axis=1)
    grain = rng.integers(-7, 8, (H // 2, W // 2)).repeat(2, 0).repeat(2, 1)
    return (a + grain[:, :, None]).clip(0, 255).astype(np.uint8)


def sound():
    SR = snd.SR
    m = np.zeros(int(LENGTH * SR))
    snd.put(m, 0.0, snd.pad([26, 38, 39], LENGTH, 500, 0.4, 1.5), 0.22)
    snd.put(m, 0.3, snd.piano(50, 3.0), 0.35)
    snd.put(m, 3.4, snd.drum(3.0), 0.9)
    snd.put(m, 3.4, snd.thunder(), 0.55)
    snd.put(m, 3.4, snd.bell(), 0.45)
    snd.put(m, 3.4, snd.pad([26, 32, 45], 3.8, 1700, 0.01, 2.0), 0.35)
    for i in range(3):
        snd.put(m, 8.0 + i, snd.heartbeat(), 0.85)
    for at in (3.08, 7.66):
        snd.put(m, at, snd.fade(snd.band(snd.noise(0.3), 800, 6000), 0.01, 0.1), 0.12)
    return snd.norm(m, 0.88)


with wave.open(out + '.wav', 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(snd.SR)
    w.writeframes((sound() * 32000).astype(np.int16).tobytes())
enc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                        '-r', str(FPS), '-i', '-', '-i', out + '.wav', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', out], stdin=subprocess.PIPE)
for i in range(int(LENGTH * FPS)):
    enc.stdin.write(card(i / FPS).tobytes())
enc.stdin.close()
assert enc.wait() == 0
os.remove(out + '.wav')

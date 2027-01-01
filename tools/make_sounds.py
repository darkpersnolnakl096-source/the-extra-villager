"""Synthesises the intro's music and sound effects. Everything is made here from sine
waves and noise, so the mod ships no one else's audio."""
import os, subprocess, wave
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src/main/resources/assets/extravillager')
SR = 44100
rng = np.random.default_rng(47)


def t(sec):
    return np.arange(int(sec * SR)) / SR


def noise(sec):
    return rng.standard_normal(int(sec * SR))


def band(x, lo, hi):
    """keeps what lies between lo and hi, with soft edges"""
    f = np.fft.rfft(x)
    hz = np.fft.rfftfreq(len(x), 1 / SR)
    gain = 1 / (1 + (lo / np.maximum(hz, 1e-3)) ** 4) / (1 + (hz / hi) ** 4)
    return np.fft.irfft(f * gain, len(x))


def norm(x, peak):
    return x / max(1e-9, np.abs(x).max()) * peak


def fade(x, a=0.005, b=0.05):
    x = x.copy()
    i, o = int(a * SR), int(b * SR)
    if i:
        x[:i] *= np.linspace(0, 1, i)
    if o:
        x[-o:] *= np.linspace(1, 0, o)
    return x


def echo(x, tail=1.2, mix=0.35):
    """a cheap room: many quiet, dulled repeats"""
    ir = noise(tail) * np.exp(-t(tail) * 5.0 / tail)
    ir = band(ir, 120, 3500)
    n = len(x) + len(ir)
    wet = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
    wet = norm(wet, np.abs(x).max())
    dry = np.pad(x, (0, len(ir)))
    return dry + wet * mix


def put(track, at, x, gain=1.0):
    i = int(at * SR)
    j = min(len(track), i + len(x))
    if j > i:
        track[i:j] += x[:j - i] * gain


# ---------------------------------------------------------------- effects
def step():
    s = t(0.22)
    crunch = band(noise(0.22), 500, 4500) * np.exp(-s * 28) * (0.6 + 0.4 * band(noise(0.22), 10, 60).clip(-1, 1))
    thud = np.sin(2 * np.pi * 80 * s) * np.exp(-s * 40)
    return norm(fade(norm(crunch, 1) + 0.8 * thud), 0.5)


def bell():
    s = t(5.0)
    out = 0
    for ratio, amp, decay in ((0.5, .5, .5), (1.0, 1, .8), (1.19, .6, 1.0), (1.5, .35, 1.4), (2.0, .55, 1.3),
                              (2.51, .3, 2.2), (3.01, .25, 2.8), (4.1, .18, 3.6)):
        out = out + amp * np.sin(2 * np.pi * 294 * ratio * s + rng.uniform(0, 6)) * np.exp(-s * decay)
    strike = band(noise(5.0), 900, 5000) * np.exp(-s * 45)
    return norm(echo(fade(out + strike * 2, 0.002, 0.3), 1.6, 0.3), 0.85)


def knock():
    s = t(0.35)
    body = sum(a * np.sin(2 * np.pi * f * s) * np.exp(-s * d) for f, a, d in ((110, 1, 22), (196, .6, 30), (420, .3, 45)))
    slap = band(noise(0.35), 600, 2500) * np.exp(-s * 70)
    return norm(echo(fade(body + slap * 0.8), 0.7, 0.3), 0.9)


def hammer():
    s = t(0.3)
    body = sum(a * np.sin(2 * np.pi * f * s) * np.exp(-s * d) for f, a, d in ((310, 1, 30), (790, .5, 40), (1650, .25, 55)))
    return norm(echo(fade(body + band(noise(0.3), 1500, 6000) * np.exp(-s * 90)), 0.5, 0.2), 0.55)


def thunder():
    s = t(5.0)
    roll = band(noise(5.0), 20, 240)
    swell = np.exp(-s * 0.9) * (0.55 + 0.45 * np.abs(band(noise(5.0), 0.5, 5)) / 0.02).clip(0, 1.6)
    crack = band(noise(5.0), 300, 6000) * np.exp(-s * 9)
    return norm(fade(norm(roll, 1) * swell + norm(crack, 0.5), 0.01, 1.2), 0.9)


def horn():
    s = t(3.2)
    out = 0
    for f in (98.0, 98.7, 146.8, 147.6):
        phase = 2 * np.pi * f * s * (1 - 0.015 * np.exp(-s * 4))
        out = out + sum(np.sin(k * phase) / k for k in range(1, 12))
    return norm(echo(fade(band(out, 60, 1500), 0.35, 0.9), 2.0, 0.45), 0.7)


def heartbeat():
    s = t(0.5)
    thump = lambda f: np.sin(2 * np.pi * f * s) * np.exp(-s * 20)
    out = np.zeros(int(0.9 * SR))
    put(out, 0.0, fade(thump(58)))
    put(out, 0.28, fade(thump(46)), 0.75)
    return norm(out, 0.9)


def rain(sec):
    hiss = band(noise(sec), 900, 7000)
    low = band(noise(sec), 90, 500)
    out = norm(hiss, 1) * 0.8 + norm(low, 1) * 0.5
    for _ in range(int(sec * 22)):
        d = t(0.02)
        put(out, rng.uniform(0, sec - 0.03), np.sin(2 * np.pi * rng.uniform(1200, 3800) * d) * np.exp(-d * 300),
            rng.uniform(0.1, 0.5))
    return fade(norm(out, 0.30), 1.5, 2.0)


# ---------------------------------------------------------------- music
def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def piano(midi, sec=3.5):
    s = t(sec)
    f = hz(midi)
    out = sum(a * np.sin(2 * np.pi * f * k * s * (1 + 0.0004 * k * k)) * np.exp(-s * (0.9 + 0.6 * k))
              for k, a in ((1, 1), (2, .45), (3, .2), (4, .1), (5, .05)))
    return fade(out, 0.006, 0.3)


def musicbox(midi):
    s = t(1.8)
    f = hz(midi)
    return fade((np.sin(2 * np.pi * f * s) + 0.35 * np.sin(2 * np.pi * f * 3.01 * s) * np.exp(-s * 5)) * np.exp(-s * 2.6), 0.003, 0.2)


def pad(midis, sec, bright=900, a=1.5, b=1.5):
    s = t(sec)
    out = 0
    for m in midis:
        for detune in (0.997, 1.0, 1.004):
            f = hz(m) * detune
            out = out + sum(np.sin(2 * np.pi * f * k * s + rng.uniform(0, 6)) / k ** 1.6 for k in range(1, 9))
    out = band(out, 30, bright) * (1 + 0.12 * np.sin(2 * np.pi * 0.17 * s))
    return fade(norm(out, 1), a, b)


def drum(sec=1.2):
    s = t(sec)
    body = np.sin(2 * np.pi * (52 + 40 * np.exp(-s * 20)) * s) * np.exp(-s * 5)
    return fade(body + band(noise(sec), 60, 900) * np.exp(-s * 25) * 0.6)


def score():
    """61 seconds, cut to the picture (a tick is 1/20 s)"""
    m = np.zeros(int(63 * SR))
    # arrival: a low D drone and a few lonely notes
    put(m, 0.0, pad([26, 38], 24.0, 600, 4.0, 3.0), 0.30)
    for at, note in ((2.0, 62), (4.6, 65), (7.4, 64), (10.4, 57), (13.4, 62), (15.6, 69), (18.6, 67), (21.0, 64)):
        put(m, at, piano(note), 0.26)
    put(m, 18.5, pad([50, 53, 57], 6.0, 1200, 2.0, 1.5), 0.20)
    # memory: warm, a music box in F major
    put(m, 24.0, pad([41, 53, 57, 60], 8.4, 1300, 1.0, 0.8), 0.22)
    tune = (77, 81, 84, 81, 79, 82, 77, 79, 81, 77, 76, 72, 74, 77, 72)
    for i, note in enumerate(tune):
        put(m, 24.3 + i * 0.5, musicbox(note), 0.22 if i < 12 else 0.17)
    put(m, 31.6, pad([44, 45], 1.2, 2500, 1.0, 0.05), 0.30)          # it turns sour
    # raid: drums that quicken, strings that climb
    put(m, 32.0, pad([26, 33, 38], 12.0, 500, 0.5, 0.5), 0.34)
    at, gap = 32.0, 1.0
    while at < 43.6:
        put(m, at, drum(), 0.55)
        put(m, at + gap * 0.66, drum(0.6), 0.28)
        at += gap
        gap = max(0.55, gap * 0.955)
    for i, note in enumerate((62, 63, 65, 66, 68, 69)):
        put(m, 35.5 + i * 1.4, pad([note, note + 7], 1.9, 2600, 0.5, 0.5), 0.10 + i * 0.022)
    # the doors: almost nothing
    put(m, 44.0, pad([38, 39], 8.0, 400, 1.5, 2.0), 0.14)
    put(m, 49.0, piano(50, 4.0), 0.30)
    # today: the same lonely notes, lower, and a last blow
    put(m, 52.5, pad([26, 38, 45], 9.0, 800, 1.5, 2.0), 0.30)
    for at, note in ((53.0, 62), (54.6, 65), (56.2, 64), (57.8, 56)):
        put(m, at, piano(note), 0.28)
    put(m, 59.4, drum(2.5), 0.85)
    put(m, 59.4, pad([26, 32], 3.0, 1500, 0.01, 2.0), 0.45)
    return norm(m, 0.72)


def save(name, x):
    os.makedirs(OUT + '/sounds', exist_ok=True)
    wav = f'/tmp/{name}.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x.clip(-1, 1) * 32000).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', wav, '-c:a', 'libvorbis', '-q:a', '4',
                    '-fflags', '+bitexact', f'{OUT}/sounds/{name}.ogg'], check=True)
    os.remove(wav)


if __name__ == '__main__':
    made = {'score': score(), 'rain': rain(24.0), 'step': step(), 'bell': bell(), 'knock': knock(),
            'hammer': hammer(), 'thunder': thunder(), 'horn': horn(), 'heartbeat': heartbeat()}
    for name, x in made.items():
        save(name, x)
        print(name, round(len(x) / SR, 1), 's')
    import json
    json.dump({n: {'sounds': [{'name': 'extravillager:' + n, 'stream': n in ('score', 'rain')}]} for n in made},
              open(OUT + '/sounds.json', 'w'), indent=1)

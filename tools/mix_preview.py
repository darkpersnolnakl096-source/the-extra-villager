"""Lays the intro's own sounds over the silent CI film, at the ticks the game played them.
usage: mix_preview.py client.log silent.mp4 out.mp4"""
import os, re, subprocess, sys

SOUNDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src/main/resources/assets/extravillager/sounds')
log, video, out = sys.argv[1:]
cues = []
for line in open(log, errors='replace'):
    m = re.search(r'CUE (\d+) (\w+) ([\d.]+) ([\d.]+)', line)
    if m:
        if int(m[1]) == 0 and m[2] == 'score':
            cues = []       # only the last run was filmed
        cues.append((int(m[1]), m[2], float(m[3]), float(m[4])))
assert cues, 'no cues in the log'
args, filters = ['ffmpeg', '-loglevel', 'error', '-y', '-i', video], []
for i, (tick, name, volume, pitch) in enumerate(cues):
    args += ['-i', f'{SOUNDS}/{name}.ogg']
    filters.append(f'[{i + 1}]asetrate={int(44100 * pitch)},aresample=44100,volume={volume},adelay={tick * 50}:all=1[a{i}]')
filters.append(''.join(f'[a{i}]' for i in range(len(cues)))
               + f'amix=inputs={len(cues)}:normalize=0,alimiter=limit=0.95,apad[mix]')
args += ['-filter_complex', ';'.join(filters), '-map', '0:v', '-map', '[mix]', '-c:v', 'copy', '-c:a', 'aac', '-shortest', out]
subprocess.run(args, check=True)
print(len(cues), 'sounds mixed')

"""Synthesized music bed + scene sound effects, mixed under the voice-over.

Everything is generated in code (numpy), so there is nothing to license: no samples, no downloads.
  * music: soft pad + pluck arpeggio + sub bass + gentle kick/hat, key / tempo / chord loop picked per video
  * sfx:   whooshes on scene cuts, clicks / chimes / ticks / thumps timed to each scene's animation events
           (the formulas mirror the ones in html/engine.html)
  * mix:   the music ducks under the voice (sidechain), sfx stay clear, loudness-normalised to -14 LUFS

mix() raises on any problem; the caller falls back to the plain voice track.
"""
import os, subprocess, zlib, wave
import numpy as np

SR = 44100


def _t(d):
    return np.arange(int(SR * d)) / SR


class Track:
    def __init__(self, dur):
        self.n = int(dur * SR)
        self.L = np.zeros(self.n)
        self.R = np.zeros(self.n)

    def put(self, sig, t, g=1.0, pan=0.0):
        i = int(round(t * SR))
        if i < 0 or i >= self.n:
            return
        seg = sig[: self.n - i]
        self.L[i:i + len(seg)] += seg * g * (1 - max(0.0, pan))
        self.R[i:i + len(seg)] += seg * g * (1 + min(0.0, pan))


# ------------------------------------------------------------------ sounds
def kick():
    t = _t(.32)
    f = 46 + 95 * np.exp(-t * 34)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def hat(rng):
    t = _t(.07)
    x = np.diff(rng.standard_normal(len(t) + 1))
    return x * np.exp(-t * 75) * .5


def pluck(f):
    t = _t(.55)
    s = np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t)
    return s * np.minimum(1, t / .004) * np.exp(-t * 8.5)


def pad(freqs, d):
    t = _t(d)
    s = np.zeros(len(t))
    for f in freqs:
        for det in (-.004, 0, .004):
            s += np.sin(2 * np.pi * f * (1 + det) * t) + .3 * np.sin(4 * np.pi * f * (1 + det) * t)
    env = np.minimum(1, t / .35) * np.minimum(1, (d - t) / .5)
    return s * env / (len(freqs) * 3)


def bass(f, d):
    t = _t(d)
    s = np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t)
    return s * np.minimum(1, t / .02) * np.minimum(1, (d - t) / .08)


def whoosh(rng, d=.5, tone=0.0):
    """Filtered-noise swell; the peak sits at the middle of the sound. tone > 0 adds a rising sine."""
    t = _t(d)
    x = rng.standard_normal(len(t))
    lows = [np.convolve(x, np.ones(k) / k, 'same') for k in (70, 24, 7)]
    pos = [.3, .5, .72]
    out = np.zeros(len(t))
    for lp, p in zip(lows, pos):
        env = np.exp(-((t / d - p) / .16) ** 2)
        out += lp * env * (3.2 if lp is lows[0] else 2.0 if lp is lows[1] else 1.1)
    out *= np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
    if tone:
        out += tone * np.sin(2 * np.pi * np.cumsum(260 + 1700 * (t / d) ** 2) / SR) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return out


def tick(f=2300, d=.04):
    t = _t(d)
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 150) + np.diff(np.random.default_rng(int(f)).standard_normal(len(t) + 1)) * np.exp(-t * 220) * .25


def click():
    t = _t(.05)
    return np.sin(2 * np.pi * 1700 * t) * np.exp(-t * 130) * .7 + np.sin(2 * np.pi * 420 * t) * np.exp(-t * 90) * .5


def chime(f, d=.7):
    t = _t(d)
    return (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 2.01 * t)) * np.exp(-t * 6) * np.minimum(1, t / .003)


def thump():
    t = _t(.28)
    f = 42 + 70 * np.exp(-t * 40)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11)


def pop(f=620):
    t = _t(.13)
    fr = f * (1 + .6 * np.minimum(1, t / .05))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 32)


# ------------------------------------------------------------------ music bed
PROGS = [[(0, 'm'), (8, 'M'), (3, 'M'), (10, 'M')],
         [(0, 'm'), (5, 'm'), (8, 'M'), (7, 'M')],
         [(0, 'm'), (3, 'M'), (10, 'M'), (8, 'M')]]
ROOTS = [110.0, 130.81, 146.83, 87.31, 98.0]
ARPS = [[0, 1, 2, 1, 2, 1, 0, 1], [0, 2, 1, 2, 0, 2, 1, 2], [2, 1, 0, 1, 2, 1, 2, 1]]


def music(dur, seed):
    rng = np.random.default_rng(seed)
    bpm = [96, 104, 112, 120][seed % 4]
    root = ROOTS[(seed // 4) % len(ROOTS)]
    prog = PROGS[(seed // 20) % len(PROGS)]
    arp = ARPS[(seed // 60) % len(ARPS)]
    spb = 60.0 / bpm
    m = Track(dur + 2)
    bars = int(dur / (spb * 4)) + 2
    for b in range(bars):
        off, kind = prog[b % 4]
        r = root * 2 ** (off / 12)
        iv = [0, 3 if kind == 'm' else 4, 7]
        tones = [r * 2 * 2 ** (i / 12) for i in iv]
        t0 = b * spb * 4
        m.put(pad(tones, spb * 4 + .6), t0, .20, pan=0)
        m.put(bass(r, spb * 4 - .05), t0, .26)
        for k in range(8):
            f = tones[arp[k % 8]] * (2 if k % 4 == 3 else 1) * 2
            m.put(pluck(f), t0 + k * spb / 2, .075, pan=(-.35 if k % 2 else .35))
        for k in range(4):
            if b >= 1 or k >= 2:
                m.put(kick(), t0 + k * spb, .30)
            m.put(hat(rng), t0 + k * spb + spb / 2, .05, pan=.25)
    # sidechain-style pump on the beat for pad/bass is baked in via the kick; now trim, fade, level
    n = int(dur * SR)
    L, R = m.L[:n].copy(), m.R[:n].copy()
    fi, fo = int(.4 * SR), int(1.0 * SR)
    env = np.ones(n)
    env[:fi] = np.linspace(0, 1, fi)
    env[-fo:] = np.linspace(1, 0, fo)
    L *= env
    R *= env
    rms = np.sqrt(np.mean(L ** 2) + 1e-9)
    g = 0.09 / rms
    return L * g, R * g


# ------------------------------------------------------------------ sfx timing (mirrors engine.html)
def _typing(fx, t0, dur, n, rng, g=.16):
    if n <= 0 or dur <= 0:
        return
    step = max(.035, dur / n)
    t = t0
    while t < t0 + dur:
        fx.put(tick(2000 + 900 * rng.random()), t, g * (.7 + .3 * rng.random()), pan=(rng.random() - .5) * .4)
        t += step * (.8 + .4 * rng.random())


_PAPER_REF = {'shot': 4, 'hook': 5, 'meet': 7, 'grid': 5, 'path': 5, 'example': 5, 'step': 5.5, 'stats': 6, 'cta': 6}


def paper_sfx(fx, sc, rng, S, D):
    """Sounds for the explainer scenes. Their animation clock is scaled by ref/duration, so event times are mapped back."""
    ty, d = sc.get('type'), sc.get('data') or {}
    k = min(1.6, max(.65, _PAPER_REF.get(ty, 5) / D))
    at = lambda t: S + t / k
    if ty == 'hook':
        for i in range(min(8, len(d.get('chips', [])))):
            fx.put(pop(420 + 55 * i), at(.9 + i * .22), .10)
        fx.put(thump(), at(3.2), .22)
    elif ty == 'shot':
        fx.put(thump(), at(.2), .22); fx.put(chime(880, .7), at(.3), .10)
    elif ty == 'meet':
        fx.put(thump(), at(.25), .30); fx.put(chime(1174.7, .8), at(.35), .14)
        for tt in (1.5, 2.3, 4.0):
            fx.put(pop(560), at(tt), .10)
    elif ty == 'grid':
        for i in range(min(10, len(d.get('items', [])))):
            fx.put(tick(1300 + 70 * i), at(.4 + i * .28), .11)
    elif ty == 'path':
        for i in range(min(5, len(d.get('steps', [])))):
            fx.put(pop(380 + 90 * i), at(.4 + i * .45), .12)
    elif ty == 'example':
        fx.put(pop(500), at(.2), .12)
        for i in range(3):
            fx.put(pop(420 + 100 * i), at(1.8 + i * .35), .11)
        fx.put(chime(1318.5, .6), at(2.6), .12)
    elif ty == 'step':
        fx.put(pop(520), at(.1), .14)
        ts = .6
        for l in d.get('terminal', []):
            n = max(1, len(l.get('text', ''))); dur = n / 34
            _typing(fx, at(ts), dur / k, n, rng, .12); ts += dur + .35
        fx.put(click(), at(ts), .3); fx.put(chime(1568, .5), at(ts + .12), .12)
    elif ty == 'stats':
        n = 28
        for i in range(n):
            fx.put(tick(1400 + 1500 * i / n), at(.5 + i * 2.0 / n), .09)
        fx.put(chime(1568, .5), at(2.55), .15)
        for tt in (1.8, 2.8, 3.6):
            fx.put(pop(600), at(tt), .10)
    elif ty == 'cta':
        n = max(4, len(d.get('search', '')))
        _typing(fx, at(1.4), 1.5 / k, n, rng, .12)
        fx.put(click(), at(4.9), .4); fx.put(chime(1760, .7), at(4.95), .14)
    else:
        fx.put(pop(560), S + .05, .12)


def scene_sfx(fx, sc, rng, first):
    S, E = sc['start'], sc['end']
    D = max(.5, E - S)
    ty = sc.get('type')
    if not first:
        fx.put(whoosh(rng, .5, .0), S - .25, .16)          # cut: whoosh peaks on the scene start
    if sc.get('data') is not None:                       # explainer (paper engine) scenes
        paper_sfx(fx, sc, rng, S, D)
        return
    if sc.get('stamp'):
        fx.put(thump(), S + D * .62, .45); fx.put(click(), S + D * .62 + .02, .30)
    if first:
        fx.put(thump(), .06, .40); fx.put(chime(1318.5, .8), .1, .12)      # channel plate slams in
    if ty == 'morph':
        tc = S + min(D * .2, .9); tl = tc + .05; tk = tl + max(.55, D * .2); tr = tk + max(.5, D * .17)
        fx.put(click(), tc, .5); fx.put(thump(), tc, .22); fx.put(tick(900), tl + .05, .12)
        fx.put(chime(1318.5), tk + .04, .16); fx.put(chime(1760, .8), tk + .12, .12); fx.put(pop(500), tr + .05, .14)
    elif ty == 'prompt':
        pr = len(sc.get('prompt', '')) or 1
        t1 = S + .4; du = min(D * .42, pr * .05 + .2); tw = max(t1 + du + .3, S + D * .58)
        fx.put(pop(560), S + .12, .15)
        _typing(fx, t1, du, pr, rng)
        fx.put(click(), t1 + du + .05, .35)
        fx.put(whoosh(rng, .42, .5), tw - .21, .30)         # vertical whip up
        fx.put(chime(988, .6), tw + .1, .10)
    elif ty == 'command':
        q = len(sc.get('query', '')) or 1
        t1 = S + .3; tt = min(D * .34, q * .07 + .2); te = S + D * .62
        fx.put(pop(500), S + .1, .14)
        _typing(fx, t1, tt, q, rng)
        fx.put(whoosh(rng, .3), t1 + tt - .05, .10)
        fx.put(click(), te, .45); fx.put(chime(1174.7), te + .3, .16); fx.put(chime(1568, .8), te + .38, .11)
    elif ty == 'kinetic':
        n = max(2, len(sc.get('words', [])) or 2)
        for i in range(n):
            fx.put(thump(), S + i * D / n, .34); fx.put(tick(1500), S + i * D / n, .12)
    elif ty == 'shapes':
        n = max(2, len(sc.get('items', [])) or 2)
        fx.put(pop(520), S + .08, .14)
        for i in range(1, n):
            fx.put(pop(420 + 120 * i), S + i * D / n, .15); fx.put(whoosh(rng, .28), S + i * D / n - .1, .08)
    elif ty == 'tabs':
        for k, tm in enumerate((S + D * .3, S + D * .55)):
            fx.put(whoosh(rng, .3), tm - .04, .12); fx.put(click(), tm + .16, .25)
    elif ty == 'bars':
        n = len(sc.get('series', [])) or 8
        for i in range(n):
            fx.put(pop(330 * 2 ** (i / 12 * 2)), S + .12 + i * .07, .10)
        fx.put(chime(1568, .5), S + D * .55, .16); fx.put(click(), S + D * .55, .25)
    elif ty == 'stack':
        n = len(sc.get('items', [])) or 2
        for i in range(n):
            fx.put(thump(), S + .04 + i * .13, .22); fx.put(whoosh(rng, .3), S + .04 + i * .13 - .12, .09)
    elif ty in ('connect', 'tasks', 'network', 'funnel', 'chatdemo', 'countchips', 'plug', 'dashboard', 'shift', 'poll', 'strikehook', 'breaking', 'person', 'profile', 'claims', 'watch'):
        fx.put(whoosh(rng, .5, .35), S - .05, .12)
        for k in range(3):
            fx.put(pop(620 + 120 * k), S + .4 + k * (D / 5), .11)
        fx.put(chime(880, .6), S + D * .72, .12)
    elif ty in ('board', 'casefile'):
        for i in range(3):
            fx.put(thump(), S + D * (.06 + i * (.08 if ty == 'casefile' else .12)) + .06, .26)
        for k, tm in enumerate((.34, .46, .58) if ty == 'casefile' else (.3, .42, .56)):
            fx.put(whoosh(rng, .3), S + D * tm, .10)
        fx.put(chime(1174.7, .7), S + D * .7, .14)
    elif ty == 'appwalk':
        for i in range(8):
            fx.put(tick(1200 + 80 * (i % 2)), S + D * (.12 + i * .028), .08)
        fx.put(click(), S + D * .46, .35); fx.put(whoosh(rng, .3), S + D * .54, .10)
        cl = len(sc.get('cmd', '')) or 12
        _typing(fx, S + D * .6, D * .2, cl, rng, .14)
        fx.put(thump(), S + D * .84, .30); fx.put(click(), S + D * .84, .35); fx.put(chime(1318.5, .8), S + D * .9, .16)
    elif ty == 'flip':
        t0 = S + D * .34
        for i in range(4):
            fx.put(click(), t0 + i * .07, .30); fx.put(tick(1800), t0 + i * .07 + .14, .10)
        fx.put(chime(1174.7, .7), t0 + .5, .14)
    elif ty == 'rundown':
        for i in range(5):
            fx.put(pop(500 + 90 * i), S + D * (.04 + i * .07), .10); fx.put(chime(1318.5 + 110 * i, .5), S + D * (.3 + i * .12), .09)
    elif ty == 'orbit':
        fx.put(whoosh(rng, .6, .4), S - .05, .14); fx.put(chime(880, .6), S + D * .0 + .5, .12)
        fx.put(whoosh(rng, .5), S + D * .5 - .05, .16); fx.put(pop(700), S + D * .5 + .45, .12)
    elif ty == 'stat' or ty == 'bignumber':
        dur = min(D * .5, 1.8); n = int(dur / .06)
        for i in range(n):
            fx.put(tick(1400 + 1500 * i / max(1, n)), S + .05 + i * .06, .10)
        fx.put(chime(1568, .5), S + .05 + dur, .14)
    elif ty == 'code':
        c = len(sc.get('cmd', '')) or 8
        cps = max(8, c / max(.8, D * .6))
        fx.put(pop(480), S + .1, .14)
        _typing(fx, S + .35, c / cps, c, rng, .14)
    elif ty == 'name' or ty == 'reveal':
        fx.put(thump(), S + .08, .34); fx.put(chime(1174.7, .8), S + .12, .14)
    elif ty in ('say', 'end', 'icon'):
        fx.put(pop(600), S + .03, .14)
    else:
        fx.put(pop(560), S + .05, .12)


# ------------------------------------------------------------------ build + mix
def _write(path, L, R):
    pcm = (np.clip(np.stack([L, R], 1), -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


def mix(manifest, total, voice_path, out_path):
    """Return out_path: voice + ducked music + sfx at -14 LUFS."""
    scenes = manifest['scenes']
    seed = zlib.crc32((scenes[0].get('narration', '') + str(manifest.get('theme', ''))).encode()) & 0xFFFFFFFF
    rng = np.random.default_rng(seed)
    base = os.path.splitext(out_path)[0]
    L, R = music(total, seed)
    _write(base + '_music.wav', L, R)
    fx = Track(total)
    for i, sc in enumerate(scenes):
        scene_sfx(fx, sc, rng, i == 0)
    n = int(total * SR)
    pk = max(np.abs(fx.L[:n]).max(), np.abs(fx.R[:n]).max(), 1e-6)
    sc_ = min(1.0, .85 / pk)
    _write(base + '_sfx.wav', fx.L[:n] * sc_, fx.R[:n] * sc_)
    fg = ("[0:a]aformat=sample_rates=44100:channel_layouts=stereo,lowpass=f=5200[mu];"
          "[1:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[fx1][fx2];"
          "[2:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[v1][v2];"
          "[mu][v1]sidechaincompress=threshold=0.02:ratio=6:attack=12:release=420:makeup=1[md];"
          "[md][fx1]sidechaincompress=threshold=0.015:ratio=8:attack=6:release=380:makeup=1[md2];"
          "[md2][fx2][v2]amix=inputs=3:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[o]")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", base + '_music.wav', "-i", base + '_sfx.wav', "-i", voice_path,
                        "-filter_complex", fg, "-map", "[o]", "-ar", "44100", "-t", f"{total:.3f}", out_path],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out_path):
        raise RuntimeError("soundtrack mix failed: " + r.stderr[-400:])
    return out_path

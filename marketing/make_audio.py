#!/usr/bin/env python3
"""Reklama videolari uchun ovoz: o'zimiz yaratgan musiqa (mualliflik huquqi muammosi yo'q) + ovoz effektlari.
Foydalanish: python3 make_audio.py events.json davomiylik_soniya chiqish.wav
events.json: [{"t": 3.2, "kind": "card"|"cap"|"win"}, ...]  (t: video boshidan soniya)"""
import json
import sys
import wave

import numpy as np

SR = 44100
BPM = 112
BEAT = 60 / BPM
rng = np.random.default_rng(7)


def env(n, attack=0.005, decay=6.0):
    t = np.arange(n) / SR
    return np.minimum(1, t / attack) * np.exp(-decay * t)


def tone(freq, dur, kind="sine", decay=6.0, attack=0.004):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if kind == "square":
        w = np.sign(np.sin(2 * np.pi * freq * t)) * 0.6 + np.sin(2 * np.pi * freq * t) * 0.4
    elif kind == "tri":
        w = 2 / np.pi * np.arcsin(np.sin(2 * np.pi * freq * t))
    else:
        w = np.sin(2 * np.pi * freq * t)
    return w * env(n, attack, decay)


def put(buf, start, sig, gain=1.0):
    i = int(start * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def noise(dur, decay=40.0, hp=True):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    if hp:  # oddiy yuqori chastota filtri
        x = np.diff(x, prepend=0)
    return x * env(n, 0.0005, decay)


def hz(note):  # MIDI nota -> chastota
    return 440.0 * 2 ** ((note - 69) / 12)


def music(dur, soft=False):
    buf = np.zeros(int(dur * SR) + SR)
    # Am - F - C - G (har biri 4 hissa): [bass, uchlik]
    prog = [(45, [57, 60, 64]), (41, [53, 57, 60]), (48, [55, 60, 64]), (43, [55, 59, 62])]
    nb = int(dur / BEAT) + 4
    for b in range(nb):
        t = b * BEAT
        root, chord = prog[(b // 4) % 4]
        put(buf, t, tone(hz(root), BEAT * 0.9, "sine", 4.0), 0.30)                    # bas
        if soft:                                                                       # yumshoq: faqat bas + yengil zarb + pad
            if b % 4 == 0:
                for n in chord:
                    put(buf, t, tone(hz(n), BEAT * 4, "sine", 0.8, 0.25), 0.09)
            if b % 2 == 0:
                k = np.arange(int(0.18 * SR)) / SR
                put(buf, t, np.sin(2 * np.pi * (50 + 60 * np.exp(-28 * k)) * k) * np.exp(-14 * k), 0.35)
            continue
        if b % 2 == 0:                                                                 # zarb (kick)
            k = np.arange(int(0.18 * SR)) / SR
            put(buf, t, np.sin(2 * np.pi * (50 + 90 * np.exp(-28 * k)) * k) * np.exp(-14 * k), 0.55)
        if b % 4 in (1, 3):                                                            # qarsak (clap)
            put(buf, t, noise(0.14, 22), 0.20)
        for h in range(2):                                                             # 8-lik arpeggio
            n = chord[(b * 2 + h) % 3] + (12 if (b * 2 + h) % 6 >= 3 else 0)
            put(buf, t + h * BEAT / 2, tone(hz(n + 12), BEAT * 0.45, "tri", 7.0), 0.16)
        put(buf, t + BEAT / 2, noise(0.04, 90), 0.07)                                  # hi-hat
        if b % 4 == 0:                                                                 # yumshoq fon (pad)
            for n in chord:
                put(buf, t, tone(hz(n), BEAT * 4, "sine", 0.8, 0.25), 0.05)
    return buf[: int(dur * SR)]


def layer(*sigs):
    out = np.zeros(max(len(x) for x in sigs))
    for x in sigs:
        out[: len(x)] += x
    return out


def sfx(kind):
    if kind == "card":
        return layer(noise(0.012, 200) * 0.7, tone(950, 0.07, "sine", 55) * 0.6)
    if kind == "cap":
        return np.concatenate([tone(880, 0.07, "tri", 25), tone(1320, 0.12, "tri", 18)]) * 0.7
    if kind == "win":
        out = np.zeros(int(1.2 * SR))
        for i, n in enumerate([72, 76, 79, 84]):
            put(out, i * 0.12, tone(hz(n), 0.5, "tri", 5.0), 0.8)
        return out
    return np.zeros(1)


def main(events_path, dur, out):
    dur = float(dur)
    ev = json.load(open(events_path))
    buf = music(dur) * 0.55
    gain = {"card": 0.5, "cap": 0.28, "win": 0.5}
    last = {}
    for e in ev:
        k, t = e["kind"], float(e["t"])
        if t < 0 or t >= dur or t - last.get(k, -9) < 0.05:
            continue
        last[k] = t
        put(buf, t, sfx(k), gain.get(k, 0.4))
    fade_in, fade_out = int(0.25 * SR), int(1.0 * SR)
    buf[:fade_in] *= np.linspace(0, 1, fade_in)
    buf[-fade_out:] *= np.linspace(1, 0, fade_out)
    peak = np.max(np.abs(buf)) or 1
    buf = buf / peak * 0.85   # tepa ovoz ~ -1.4 dB
    pcm = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())



def soft_bed(dur, out):
    """Ovozli video uchun fon: "ting-ting" effektlarsiz, yumshoq va pastroq musiqa."""
    dur = float(dur)
    buf = music(dur, soft=True)
    fi, fo = int(0.3 * SR), int(1.0 * SR)
    buf[:fi] *= np.linspace(0, 1, fi); buf[-fo:] *= np.linspace(1, 0, fo)
    buf = buf / (np.max(np.abs(buf)) or 1) * 0.8
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(buf, -1, 1) * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    main(*sys.argv[1:4])

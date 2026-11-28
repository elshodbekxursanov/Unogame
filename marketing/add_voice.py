#!/usr/bin/env python3
"""Tayyor videoga ovoz (voice-over) qo'shadi. Ovoz gapirganda musiqa o'zi pasayadi (ducking).

Variant 1: har bir jumla alohida fayl (vaqtlar voice/matnlar.json dagi bilan bir xil bo'ladi):
    python3 add_voice.py reel-2-ilovasiz jumla1.mp3 jumla2.mp3 jumla3.mp3 jumla4.mp3
Variant 2: hamma matn bitta uzluksiz yozuv (masalan telefon ovoz yozgichi):
    python3 add_voice.py reel-2-ilovasiz --butun mening_ovozim.m4a [--boshlanish 0.5]
Natija: assets/<nom>-ovozli.mp4 (asl video o'zgarmaydi)."""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from voice_fx import chain  # noqa: E402


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nom", help="video nomi (assets/ ichida), masalan reel-2-ilovasiz")
    ap.add_argument("jumlalar", nargs="*", help="jumla fayllari (matnlar.json dagi tartibda)")
    ap.add_argument("--butun", help="hamma matn bitta uzluksiz ovoz fayli")
    ap.add_argument("--boshlanish", type=float, default=0.5, help="--butun uchun: ovoz boshlanadigan soniya (standart 0.5)")
    ap.add_argument("--musiqa", type=float, default=0.55, help="musiqa balandligi 0..1 (standart 0.75)")
    ap.add_argument("--tovush", type=float, default=-0.7, help="ovoz balandligi, yarim tonda (manfiy = chuqurroq, masalan -1.5)")
    ap.add_argument("--tozalamasdan", action="store_true", help="ovozni tozalash/yaxshilashni o'chirish")
    ap.add_argument("--eski-musiqa", action="store_true", help="videodagi asl musiqa va effektlarni saqlash (\"ting\" tovushlari bilan)")
    a = ap.parse_args()

    video = os.path.join(HERE, "assets", f"{a.nom}.mp4")
    if not os.path.exists(video):
        sys.exit(f"Video topilmadi: {video}")
    total = probe(video)

    if a.butun:
        voices = [(a.butun, a.boshlanish)]
    else:
        lines = json.load(open(os.path.join(HERE, "voice", "matnlar.json")))[a.nom]
        if len(a.jumlalar) != len(lines):
            sys.exit(f"{a.nom} uchun {len(lines)} ta jumla fayli kerak, {len(a.jumlalar)} ta berildi. Matnlar: voice/matnlar.json")
        voices = []
        prev_end = 0.0
        for f, ln in zip(a.jumlalar, lines):
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                       capture_output=True, text=True).stdout.strip() or 0)
            st = max(ln["start"], prev_end + 0.1)  # jumlalar bir-birining ustiga tushmasin
            voices.append((f, st))
            prev_end = st + dur - 0.1
    for f, _ in voices:
        if not os.path.exists(f):
            sys.exit(f"Ovoz fayli topilmadi: {f}")

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", video]
    bed = None
    if not a.eski_musiqa:   # yangi yumshoq fon: effektlarsiz
        import tempfile
        sys.path.insert(0, HERE)
        from make_audio import soft_bed
        bed = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        soft_bed(total, bed)
    for f, _ in voices:
        cmd += ["-i", f]
    n_in = len(voices) + 1
    if bed:
        cmd += ["-i", bed]
    parts = []
    for i, (_, start) in enumerate(voices, 1):
        ms = int(start * 1000)
        parts.append(f"[{i}:a]{chain(polish=not a.tozalamasdan, pitch=a.tovush)},adelay={ms}|{ms}[v{i}]")
    vlabels = "".join(f"[v{i}]" for i in range(1, len(voices) + 1))
    # ovoz yo'lini video oxirigacha sukut bilan to'ldiramiz (aks holda musiqa ovoz tugagach to'xtab qoladi)
    parts.append(f"{vlabels}amix=inputs={len(voices)}:normalize=0:duration=longest,loudnorm=I=-14:TP=-2:LRA=7,"
                 f"aresample=44100,apad=whole_dur={total:.3f}[vn]")
    parts.append("[vn]asplit=2[vs][vo]")
    parts.append(f"[{n_in if bed else 0}:a]volume={a.musiqa},aformat=channel_layouts=mono[m]")
    parts.append("[m][vs]sidechaincompress=threshold=0.02:ratio=8:attack=10:release=350[md]")
    parts.append("[md][vo]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89[out]")
    out = os.path.join(HERE, "assets", f"{a.nom}-ovozli.mp4")
    cmd += ["-filter_complex", ";".join(parts), "-map", "0:v", "-map", "[out]", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", f"{total:.3f}", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print(f"Tayyor: {out} ({probe(out):.1f} s)")


if __name__ == "__main__":
    main()

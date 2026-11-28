#!/usr/bin/env python3
"""Ovoz yozuvini tozalab, alohida fayl qilib beradi (eshitib ko'rish uchun).
    python3 clean_voice.py mening_ovozim.m4a tozalangan.wav
    python3 clean_voice.py mening_ovozim.m4a tozalangan.wav --tovush -1.5    # biroz chuqurroq ovoz"""
import argparse
import subprocess

from voice_fx import chain

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("kirish")
ap.add_argument("chiqish")
ap.add_argument("--tovush", type=float, default=0.0, help="ovoz balandligi, yarim tonda (manfiy = chuqurroq, ±3 gacha tabiiy)")
ap.add_argument("--tozalamasdan", action="store_true", help="faqat balandlikni tenglash, shovqin tozalashsiz")
a = ap.parse_args()
fx = chain(polish=not a.tozalamasdan, pitch=a.tovush, trim=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.kirish, "-af", f"{fx},loudnorm=I=-16:TP=-2:LRA=7", "-ar", "44100", a.chiqish], check=True)
print("Tayyor:", a.chiqish)

"""Ovoz tozalash zanjiri (ffmpeg filtrlari): shovqin, aks-sado, notekis balandlik, "s" tovushi."""


def chain(polish: bool = True, pitch: float = 0.0, trim: bool = True) -> str:
    """ffmpeg audio filtri qatori.
    polish: shovqinni kamaytirish, tenglash, siqish. pitch: yarim ton (manfiy = chuqurroq, masalan -1.5).
    trim: yozuv boshidagi sukunatni kesish (ovoz aniq berilgan soniyada boshlansin)."""
    f = ["aresample=44100", "aformat=channel_layouts=mono"]
    if polish:
        f += [
            "highpass=f=80",                       # past gumburlash, shamol, stol zarbasi
            "afftdn=nr=18:nf=-30:tn=1",            # fon shovqinini kamaytirish (shovqin darajasini o'zi kuzatadi)
            "equalizer=f=220:t=q:w=1:g=-2.5",      # "bochka" aks-sadosi, xonadagi gumburlash
            "equalizer=f=3000:t=q:w=1:g=3",        # aniqlik, so'zlar tushunarli bo'lsin
            "equalizer=f=9500:t=h:w=0.7:g=2",      # yengillik ("havo")
            "deesser=i=0.35",                      # o'tkir "s", "sh" tovushlarini yumshatish
        ]
    if trim:   # shovqin kamaytirilgandan KEYIN: boshidagi sukunatni kesamiz
        f.append("silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.08")
    if polish:
        f.append("acompressor=threshold=0.08:ratio=3:attack=8:release=160:makeup=3")   # baland-past farqini tenglash
    if pitch:
        f.append(f"rubberband=pitch={2 ** (pitch / 12):.4f}")   # tezlikni o'zgartirmay ovoz balandligini surish
    return ",".join(f)

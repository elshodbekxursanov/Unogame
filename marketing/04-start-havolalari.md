# Kuzatuv havolalari

Har bir reklama joyi uchun alohida havola ishlating. Shunda botda ko'rasiz: qaysi reklama necha odam keltirdi va nechtasi o'ynadi.

**Havola shakli:** `https://t.me/BOT_NOMI?start=src_KOD`
`BOT_NOMI` o'rniga botingizning username'ini yozing (@ belgisisiz). KOD: lotin harflari, raqam, `_` va `-`, 40 belgigacha.

| Joyi | Havola kodi | To'liq havola |
|---|---|---|
| Instagram bio | `src_ig_bio` | `t.me/BOT_NOMI?start=src_ig_bio` |
| Story 1 (tanishtirish) | `src_ig_story1` | `t.me/BOT_NOMI?start=src_ig_story1` |
| Story 2 (chaqiriq) | `src_ig_story2` | `t.me/BOT_NOMI?start=src_ig_story2` |
| Story 3 (jamoa) | `src_ig_story3` | `t.me/BOT_NOMI?start=src_ig_story3` |
| Reel 1 | `src_ig_reel1` | `t.me/BOT_NOMI?start=src_ig_reel1` |
| Reel 6 (taklif) | `src_ig_reel6` | `t.me/BOT_NOMI?start=src_ig_reel6` |
| Pullik reklama 1/2/3 | `src_ig_ad1` / `ad2` / `ad3` | `t.me/BOT_NOMI?start=src_ig_ad1` |
| TikTok / YouTube | `src_tt_*`, `src_yt_*` | to'liq ro'yxat: `06-youtube-tiktok.md`, 4-bo'lim |
| Telegram guruh | `src_tg_guruh` | `t.me/BOT_NOMI?start=src_tg_guruh` |
| Blogger (ISM) | `src_blogger_ISM` | `t.me/BOT_NOMI?start=src_blogger_ISM` |

## Natijani ko'rish
Admin akkauntingizdan botda `/admin` yozing. "📈 Manbalar (kirgan / o'ynagan)" ro'yxatida ko'rasiz, masalan:
```
• ig_bio: 120 / 54
• ig_story1: 31 / 17
```
**Birinchi raqam** botga kirganlar, **ikkinchisi** kamida bitta o'yin o'ynaganlar.

## Qoidalar va cheklovlar
- Instagram'da **reel izohida havola bosilmaydi**: reel uchun bio'dagi havola ishlaydi (hammasi `src_ig_bio` ga yoziladi). Reel qaysi biri keltirganini bilish uchun reel'ning oxirida "Izohga **O'YNA** deb yozing, havolani yuboraman" deb chaqirib, javobda reelga mos havolani (`src_ig_reelN`) yuborishingiz mumkin.
- **Story'larda** havola stikeri hamma akkauntlarda bor: har bir story uchun alohida kodli havola qo'ying.
- Odam **birinchi kirgan** havola hisobga olinadi: keyin boshqa havoladan kirsa, manba o'zgarmaydi.
- Do'st taklifi alohida: `?start=ref_ID` (profildagi "Do'stni taklif qil" tugmasi o'zi yaratadi), manba hisobiga kirmaydi.
- Havolada shaxsiy ma'lumot (ism, telefon) bo'lmasin.

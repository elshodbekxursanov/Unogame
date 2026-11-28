# Karta Jangi: reklama paketi (Instagram, TikTok, YouTube)

Bu papkada botni Instagram, TikTok va YouTube orqali targ'ib qilish uchun hamma narsa bor. Hammasi o'zbekcha, nusxa olib ishlatsa bo'ladi.

| Fayl | Nima |
|---|---|
| `01-reja-30-kun.md` | 30 kunlik reja: auditoriya, kontent ustunlari, haftalik jadval, o'sish usullari, ko'rsatkichlar |
| `02-reels-stsenariylar.md` | 12 ta reel stsenariysi (hook, sahnalar, ekrandagi matn, caption, hashtag) |
| `03-matnlar.md` | Bio variantlari, post va story matnlari, bloggerga xat, izohlarga javoblar, reklama matnlari |
| `04-start-havolalari.md` | Har bir reklama uchun alohida havola va natijani botda ko'rish |
| `05-ishga-tushirish-royxati.md` | Reklamadan OLDIN qilinadigan ishlar (BotFather, server, huquqiy) |
| `voice/` | **Ovozlashtirish:** o'zbekcha ovoz matnlari (vaqtlari bilan), ovozni videoga qo'shish dasturi (`add_voice.py`) va qo'llanma |
| `maxfiylik-siyosati.md` | Maxfiylik siyosati shabloni |
| `06-youtube-tiktok.md` | YouTube Shorts va TikTok: formatlar, captionlar, sarlavhalar, havolalar, 2 haftalik jadval |
| `assets/` | Tayyor rasmlar (story, post, muqova, bot rasmi, YouTube muqovasi va banneri) va `reel-1.mp4` (hamma platformaga mos 9:16 video) |
| `make_assets.js` | Rasm va videoni qayta yaratish skripti |

## Tayyor videolar (`assets/`, hammasi 1080×1920, uch platformaga mos)
| Fayl | Davomiyligi | Nimani ko'rsatadi | Stsenariy |
|---|---|---|---|
| `reel-1.mp4` | ~25 s | Botlarga qarshi o'yin, +2/+4 hujum, «OXIRGI!» | 1 |
| `reel-2-ilovasiz.mp4` | ~15 s | «Ilova yuklash shart emas», bir bosishda o'yin | 5 |
| `reel-3-xona.mp4` | ~30 s | Xona yaratish → kod → do'st kiradi → birga o'ynash | 6 |

**Ovoz:** videolarda tayyor musiqa va ovoz effektlari bor (karta tashlash, sarlavha o'zgarishi, g'alaba). Musiqani men o'zim yaratganman, shuning uchun mualliflik huquqi muammosi yo'q. Xohlasangiz, Instagram/TikTok ichida trend musiqa qo'shib, bizning musiqani o'chirib qo'yishingiz mumkin. Ekrandagi sarlavhalar videoning ichiga o'rnatilgan. Yangi musiqa uslubi uchun `make_audio.py` ni o'zgartiring.
**Eng yaxshi usul:** bu videolar tezkor boshlanish uchun. Vaqt bo'lsa, o'zingiz telefonda o'yinni yozing (haqiqiy reaksiya va ovoz bilan), bu odatda yaxshiroq ishlaydi.
**Yangi video yaratish:** `make_assets.js` dagi `CLIPS` ro'yxatiga yangi element qo'shing (sarlavhalar jadvali + harakatlar), so'ng `node make_assets.js video` (yoki faqat bittasi: `node make_assets.js video reel-2`).

## Bugun qilinadigan ishlar (tartib bilan)
1. **Nom masalasi:** "UNO" Mattel savdo belgisi. Reklama uchun neytral nom ishlatilgan (**Karta Jangi**). Botning Telegram'dagi nomi va username'ini ham o'zgartiring (`05` fayl, 1-bo'lim). Bu reklamadan **oldin** qilinadi, chunki username o'zgarsa eski havolalar ishlamay qoladi.
2. **Server:** Elastic IP ulang, zaxira nusxani serverdan tashqariga oling, uptime monitor qo'ying (`05` fayl, 3-bo'lim).
3. **Maxfiylik:** bot ichida `/maxfiylik` tayyor. Siyosatni kanalingizga ham joylang (`maxfiylik-siyosati.md`).
4. **Instagram profil:** `assets/avatar-640.png` ni rasm qiling, bio'ni `03-matnlar.md` dan tanlang, havola: `t.me/BOT_NOMI?start=src_ig_bio`.
5. **3 ta akkauntdan sinang:** o'ynash, xona yaratish, do'stni taklif qilish (`ref_`), obuna to'sig'i.
6. **Birinchi 3 ta reel** yozing (`02` fayl: 1, 3, 5-stsenariylar). `assets/reel-1.mp4` tayyor video, uni birinchi bo'lib joylashingiz mumkin.
7. **TikTok va YouTube:** shu `reel-1.mp4` ni suv belgisisiz uchala platformaga joylang, har biriga o'z captioni (`06` fayl). YouTube banneri va muqovasi `assets/` da.
8. **Story'lar:** `assets/story-1/2/3-*.png` ni joylab, havola stikerini qo'ying (har biriga alohida `src_ig_storyN` havolasi).
9. **Natijani kuzating:** botda `/admin`: "Manbalar (kirgan / o'ynagan)".

## Rasm va videoni qayta yaratish
Nom, rang yoki matn o'zgarsa:
```bash
cd marketing
node make_assets.js            # hammasi (ekranlar + rasmlar + reel), ~4 daqiqa
node make_assets.js compose    # faqat rasmlarni qayta yig'ish (tezkor, matnlarni o'zgartirganda)
node make_assets.js video      # faqat reel
```
Talab: Node.js + Playwright, ffmpeg, Python (numpy), backend uchun Python muhiti (`VENV=/yo'l/venv`).
Eng yaxshi sifat uchun reelni telefondan ekranni yozib olish (screen recording) bilan ham tayyorlang: `assets/reel-1.mp4` tezkor boshlanish uchun.

> Eslatma: bu hujjatlardagi raqamlar va maqsadlar **taxminiy boshlang'ich yo'nalishlar**, natija kafolati emas.

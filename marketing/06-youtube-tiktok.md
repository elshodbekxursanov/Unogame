# YouTube (Shorts) va TikTok

> Platforma qoidalari (havola, musiqa, uzunlik) tez-tez o'zgaradi. Bu hujjatda umumiy yo'nalish berilgan, joylashdan oldin platformaning joriy yordam sahifasini tekshiring.

## 1. Bitta video, uch platforma
Hammasi **vertikal 9:16 (1080×1920)**. `assets/reel-1.mp4`, `reel-2-ilovasiz.mp4`, `reel-3-xona.mp4` tayyor "asosiy nusxalar" (suv belgisisiz). Qoida: har bir platformaga **o'z suv belgisisiz faylni** joylang. TikTok'dan yuklab olingan (suv belgili) videoni Reels/Shorts'ga qo'ymang: platformalar bunday videolarni kamroq ko'rsatadi.

| | Instagram Reels | TikTok | YouTube Shorts |
|---|---|---|---|
| Ideal uzunlik | 15–30 s | 15–40 s | 20–45 s (3 daqiqagacha mumkin) |
| Nimani yaxshi ko'radi | chiroyli, tez, saqlash/ulashish | **trend, ovoz, hook, izohlarga javob** | **qidiruv (sarlavha), o'rgatish, takroriy ko'rish** |
| Havola | bio + story stikeri | bio (Business akkaunt yoki yetarli obunachi bo'lsa, tekshiring) | kanal tavsifi va video tavsifi, izohni mahkamlash (Shorts'da bosiladigan havola cheklangan bo'lishi mumkin) |
| Takrorlash | haftada 4–5 | **kuniga 1–2** | haftada 4–7 |
| Eng yaxshi stsenariylar (`02` fayl) | 1, 3, 6, 9, 11 | 2, 3, 8, 10, 12 (kulgi/chaqiriq) | 4, 5, 6, 9 (o'rgatish/qiymat) |

## 2. TikTok
- **Akkaunt:** Business akkaunt (statistika) yoki oddiy; nomi `Karta Jangi | Telegram o'yin`, rasm `assets/avatar-640.png`.
- **Birinchi 1 soniya:** darrov ko'rinadigan harakat va ekranda katta matn ("U +4 tashladi 😭"). Menyudan boshlamang.
- **Ovoz:** trend ovozlarni ishlating, lekin biznes akkauntlarda faqat TikTok'ning "tijorat musiqa kutubxonasi" musiqasi ruxsat etilishi mumkin (tekshiring). Eng xavfsiz: o'z ovozingiz.
- **Izohlarga video bilan javob** ("Reply with video"): savol bergan izohga qisqa video javob. Bu eng yaxshi o'sish usullaridan.
- **Chaqiriq (challenge):** "Botlarga qarshi 3 g'alaba" (stsenariy 8). Odamlar o'z videolarini olsin, Duet/Stitch qilsin.
- **Captionlar:** qisqa, savol bilan tugasin.
  1. `U +4 tashladi 😭 sen ham shunday qilarmiding? #kartaoyini #telegram`
  2. `Oxirgi kartada aytishni unutdim 😬 #oyin #kulgi #uzbekistan`
  3. `Botlarni yuta olasanmi? 🤖 havola bio'da #telegrambot #mobiloyin`
  4. `Do'sting bilan o'ynama… do'stlik buziladi 😂 #kartaoyini`
- **Hashtag:** 3–5 ta (#kartaoyini #telegrambot #uzbekistan #oyin #fyp). UNO hashtagi yo'q.
- **Joylash vaqti:** O'zbekiston vaqti bilan 19:00–23:00, 12:00–14:00 (sinab, o'zingizga mosini toping).

## 3. YouTube
- **Kanal:** nomi `Karta Jangi`, avatar `assets/avatar-640.png`, banner `assets/youtube-banner-2560x1440.png` (markazdagi xavfsiz zonada yozuv), tavsifda bot havolasi (`src_yt_bio`).
- **Shorts uchun sarlavha (qidiruvga mos, ≤100 belgi)** va qisqa tavsif:
  1. `Telegram'da bepul karta o'yini | Do'stlar bilan o'yna #shorts`
  2. `5 soniyada karta o'yini qoidalari #shorts`
  3. `Botlarni yuta olasanmi? Telegram o'yini #shorts`
  4. `Do'stlar bilan onlayn karta o'yini: ilovasiz #shorts`
  5. `+4 hujum! Oxirgi kartada nima bo'ladi? #shorts`
  **Tavsif shabloni:** `Telegram ichida bepul karta o'yini. O'ynash: [havola] · Do'stlar bilan xona yarating yoki botlarga qarshi mashq qiling. #shorts #kartaoyini #telegram`
- **Qidiruv so'zlari (tavsif va sarlavhada ishlating):** bepul karta o'yini, karta o'yini do'stlar bilan, telegram o'yin, telegram bot o'yin, onlayn karta o'yini, ilovasiz o'yin.
- **Uzun video (haftada 1, 5–8 daqiqa):** "Karta Jangi: to'liq qoidalar va 1 ta o'yin" (o'rgatish + o'yin). **Muqova:** `assets/youtube-thumb-1280x720.png` (yirik yozuv, 1 ta aniq g'oya). Videoning birinchi 15 soniyasida nimani ko'rsatishni va'da qiling.
- **Pleylistlar:** "Qoidalar", "Botlarga qarshi", "Do'stlar bilan".
- **Hamjamiyat:** haftada 1 so'rovnoma ("Qaysi qoidani tushuntiray?"), mahkamlangan izohda bot havolasi.
- **Yakuniy ekran (end screen):** keyingi video + obuna tugmasi (uzun videolarda).

## 4. Kuzatuv havolalari (platformaga qarab)
`04-start-havolalari.md` dagi jadvalga qo'shimcha:
| Joyi | Kod | Havola |
|---|---|---|
| TikTok bio | `src_tt_bio` | `t.me/BOT_NOMI?start=src_tt_bio` |
| TikTok video 1, 2, … | `src_tt_v1`, `src_tt_v2` | `t.me/BOT_NOMI?start=src_tt_v1` |
| YouTube kanal tavsifi | `src_yt_bio` | `t.me/BOT_NOMI?start=src_yt_bio` |
| YouTube Short 1, 2, … | `src_yt_s1`, `src_yt_s2` | `t.me/BOT_NOMI?start=src_yt_s1` |
| YouTube uzun video | `src_yt_long1` | `t.me/BOT_NOMI?start=src_yt_long1` |
| TikTok/YouTube reklama | `src_tt_ad1`, `src_yt_ad1` | `t.me/BOT_NOMI?start=src_tt_ad1` |
Natijani botda `/admin` → "Manbalar" ro'yxatida ko'rasiz: `ig_*` (Instagram), `tt_*` (TikTok), `yt_*` (YouTube): qaysi platforma yaxshi ishlayotganini taqqoslang.

## 5. Birinchi 2 hafta (uch platforma)
| Kun | Instagram | TikTok | YouTube |
|---|---|---|---|
| 1 | Profil + `reel-1` | Profil + `reel-1` | Kanal + banner + `reel-1` (Short) |
| 2 | Stsenariy 3 | Stsenariy 3 | Stsenariy 5 |
| 3 | Stsenariy 4 | Stsenariy 2 | Stsenariy 4 |
| 4 | Story seriyasi | Stsenariy 10 | Stsenariy 6 |
| 5 | Stsenariy 6 | Stsenariy 8 (chaqiriq) | Stsenariy 5 qayta (boshqa hook) |
| 6 | "O'yin kechasi" (6 kishi) | "O'yin kechasi" qisqartirilgan | Uzun video: qoidalar + o'yin |
| 7 | Tahlil | Tahlil: eng yaxshi 2 videoni topish | Tahlil |
| 8–14 | Eng yaxshi formatni 3 marta qayta | Eng yaxshi formatni 5–7 marta (kuniga 1–2) | Eng yaxshi mavzu bo'yicha 4 ta Short |
**Qoida:** hamma joyda bir xil video **bir kunda** emas, 1–2 kun farq bilan joylang va har safar caption/sarlavhani platformaga moslang.

## 6. Qoidalar va ehtiyotkorlik
- Pul yutuq va'da qilmang: tangalar o'yin ichidagi ball.
- "UNO" nomini sarlavha, hashtag, tavsif va ovozda ishlatmang.
- Boshqa odamlarning yuzi/ismi faqat roziligi bilan.
- 13+ auditoriya (TikTok va YouTube bolalarga yo'naltirilgan kontent uchun alohida qoidalari bor; bolalar uchun deb belgilamang va bolalarga yo'naltirilgan reklama qilmang).

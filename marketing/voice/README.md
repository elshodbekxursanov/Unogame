# Videolarni ovozlashtirish (voice-over)

Videolar tayyor (musiqa + effektlar bilan), endi ularga **gapirib aytadigan ovoz** qo'shiladi. Matnlar va vaqtlar tayyor, ovoz esa ikki yo'l bilan olinadi.

## Matnlar (har bir jumla videoning ko'rsatilgan soniyasida boshlanadi)

**`reel-1` (botlarga qarshi, ~23 s)**
| Soniya | Matn |
|---|---|
| 0.6 | Telegram ichida bepul karta o'yini! |
| 3.4 | Botlarga qarshi mashq qil. |
| 6.2 | Rangi yoki raqami mos kartani tashla. |
| 11.2 | Plyus ikki va plyus to'rt bilan hujum qil! |
| 16.2 | Oxirgi kartada «oxirgi» deyishni unutma! |
| 20.2 | Havola profilda. Hoziroq o'yna! |

**`reel-2-ilovasiz` («ilova yo'q», ~15 s)**
| Soniya | Matn |
|---|---|
| 0.4 | Ilova yuklash shart emas! |
| 3.2 | Telegram ichida bir bosishda ochiladi. |
| 6.2 | Bepul. Do'stlar bilan yoki botlarga qarshi. |
| 11.2 | Havola profilda. O'yna! |

**`reel-3-xona` («do'stni chaqir», ~28 s)**
| Soniya | Matn |
|---|---|
| 0.4 | Do'stlar bilan o'ynash atigi o'n soniya! |
| 2.6 | Birinchi: xona yarating. |
| 6.4 | Ikkinchi: kodni do'stingizga yuboring. |
| 10.2 | Uchinchi: do'stingiz kod bilan kiradi. |
| 14.7 | Oltita odamgacha birga o'ynang. Botlar ham qo'shiladi! |
| 22.2 | Havola profilda. Hoziroq boshlang! |

(Matnlarning mashinaga qulay shakli: `matnlar.json`. Matnni o'zgartirsangiz, vaqtlar ham mosligini tekshiring: bir jumla taxminan soniyasiga 13–15 harf tezligida o'qiladi.)

## 1-yo'l: o'zingizning ovozingiz (tavsiya: bepul, ishonchli, haqiqiy; montaj qilinadi)
1. Telefonda ovoz yozgichni oching, shovqinsiz xonada yozing.
2. Har bir videoning matnini **energiya bilan, tabassum bilan** o'qing. Ikki usul:
   - **Jumla-jumla:** har bir jumlani alohida yozing (osonroq, vaqti aniq mos tushadi). Shunda menga jumlalarni tartib bilan yuboring.
   - **Hammasi bir yozuvda:** butun matnni uzluksiz o'qing, men boshlanish vaqtini to'g'rilayman. Jumlalar orasida videodagi vaqtga yaqin pauza qiling.
3. Yozuvlarni (m4a, mp3 yoki wav) shu suhbatga yuboring (agar yuborib bo'lmasa, repoga `marketing/voice/` papkasiga joylab ayting).
4. Men ularni videoga mos qilib qo'shaman: musiqa siz gapirganda o'zi pasayadi, ovoz balandligi tenglashtiriladi. Natija: `assets/<nom>-ovozli.mp4`.

## Ovozim yoqmaydi: montaj va tozalash
Ovozingizni men **montaj qilaman**, bu avtomatik, har safar qo'shilganda ishlaydi:
- **Shovqin kamaytiriladi** (fon shovqini, xona gumburlashi, kompyuter/shamol); sinovda signal/shovqin farqi taxminan 10 dB dan 25 dB gacha yaxshilandi (sun'iy signalda).
- **Aks-sado va "bochka" tovushi** kamayadi, **so'zlar aniqroq** eshitiladi, o'tkir **"s"/"sh"** yumshatiladi.
- **Baland va past qismlar tenglanadi**, hamma videoda ovoz balandligi bir xil bo'ladi.
- **Boshidagi sukunat kesiladi**, jumla aniq berilgan soniyada boshlanadi.
- Ixtiyoriy: **ovozni biroz chuqurroq yoki yuqoriroq** qilish (tezlik o'zgarmaydi, ±2–3 yarim tongacha tabiiy): `--tovush -1.5`.
- Eshitib ko'rish uchun alohida: `python3 clean_voice.py mening_ovozim.m4a tozalangan.wav`.

**Nimani qila olmayman:** ovozni boshqa odamning ovoziga aylantirib bo'lmaydi va yomon o'qishni (xato talaffuz, past energiya, tez-tez to'xtash) tuzatib bo'lmaydi. Eng yaxshi natija uchun yozishda:
1. **Mikrofonni og'izdan ~15 sm** (tirsak uzunligining yarmi) tutib, **yumshoq xonada** yozing (shkaf oldida, yostiqlar yoki ko'rpa orasida yaxshi, bo'sh xona va devor yomon).
2. **Shovqinni o'chiring** (televizor, shamollatgich, derazani yoping).
3. Matnni **tabassum bilan, energiya bilan** o'qing (monoton ovoz hamma narsadan ko'ra yomon eshitiladi). Har jumlani 2–3 marta yozing, eng yaxshisini yuboring.
4. Telefon ovoz yozgichda yozing (video kamera rejimi emas), balandligi o'rtacha bo'lsin (juda baland bo'lib "chirillamasin").

## 2-yo'l: sun'iy o'zbekcha ovoz (vidIQ orqali)
vidIQ'da o'zbekcha ovozlar bor: **Asilbek (reklama uchun)**, Davronbek (jurnalist), Sarhad (rivoyatchi), Javohir. Hamma uch videoning matni (jami ~570 belgi) **bitta so'rov**da yuboriladi: narxi 28 kreditgacha (1000 belgigacha).
**Hozirgi holat:** hisobingizda **3 kredit** bor, shuning uchun hozir yaratib bo'lmaydi. Kreditlar **15-dekabrda 150 gacha yangilanadi**, yoki tarifni oshirsangiz/kredit sotib olsangiz, shu zahoti qilaman. Sun'iy ovoz o'zingizniki kabi jonli chiqmaydi, lekin bepul ishlatiladigan tayyor sifat beradi.

## 3-yo'l: boshqa ovoz xizmati
Istalgan o'zbekcha ovoz ilovasi yoki xizmati (yoki ovozi yaxshi do'stingiz/diktor) bilan matnni yozib oling va audioni yuboring: 1-yo'ldagi kabi qo'shaman.

## Qo'lda qo'shish (ixtiyoriy, texnik foydalanuvchilar uchun)
```bash
cd marketing
# har bir jumla alohida fayl (matnlar.json dagi tartibda):
python3 add_voice.py reel-2-ilovasiz j1.mp3 j2.mp3 j3.mp3 j4.mp3
# yoki hammasi bitta uzluksiz yozuv (ovoz 0.5-soniyadan boshlanadi):
python3 add_voice.py reel-2-ilovasiz --butun mening_ovozim.m4a --boshlanish 0.5
```
Natija `assets/reel-2-ilovasiz-ovozli.mp4` (asl video o'zgarmaydi). Talab: ffmpeg.

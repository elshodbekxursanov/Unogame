"""Do'kon: tangaga sotib olinadigan bezaklar. Faqat ko'rinish, o'yin adolatiga ta'sir qilmaydi.
Rasmlari frontend/src/cosmetics.js da (id bo'yicha), bu yerda esa id, nom, narx va qoidalar."""

# kategoriya: (nomi, bitta tanlanadigan slotmi)
CATS = {
    "back": "Karta orqasi",
    "skin": "Karta uslubi",
    "table": "Stol",
    "frame": "Avatar ramkasi",
    "title": "Unvon",
    "emoji": "Reaksiyalar",
    "bg": "Fon",
    "fx": "Karta effekti",
    "win": "G'alaba effekti",
    "name": "Ism uslubi",
    "aura": "Yurish nuri",
    "btn": "OXIRGI tugmasi",
}

FIT_CATS = {"hero": "Qahramon", "skel": "Skelet rangi", "lgskin": "Liga qalqoni", "arena": "Arena"}   # CATS da yo'q: Uno do'konida ko'rinmaydi, FIT DUEL do'konida chiqadi

# (id, kategoriya, nomi, narxi, belgi/qo'shimcha)
_ITEMS = [
    ("back_classic", "back", "Klassik", 0, "🎴"),
    ("back_ocean", "back", "Okean", 200, "🌊"),
    ("back_fire", "back", "Olov", 400, "🔥"),
    ("back_forest", "back", "O'rmon", 400, "🌲"),
    ("back_pink", "back", "Gul", 500, "🌸"),
    ("back_black", "back", "Karbon", 700, "🖤"),
    ("back_ice", "back", "Muz", 900, "❄️"),
    ("back_gold", "back", "Oltin folga", 1000, "✨"),
    ("back_galaxy", "back", "Galaktika", 1200, "🌌"),
    ("back_neon", "back", "Neon shahar", 1300, "💜"),
    ("back_royal", "back", "Qirollik", 1500, "👑"),
    ("back_dragon", "back", "Ajdaho", 1800, "🐉"),
    ("back_diamond", "back", "Olmos", 2500, "💎"),
    ("back_aurora", "back", "Shimoliy yog'du", 5000, "🌠"),
    ("back_holo", "back", "Golografik", 8000, "🪩"),

    ("skin_classic", "skin", "Oddiy", 0, "🃏"),
    ("skin_gold", "skin", "Oltin hoshiya", 600, "🥇"),
    ("skin_ice", "skin", "Muzdek", 600, "🧊"),
    ("skin_onyx", "skin", "Oniks", 800, "⚫"),
    ("skin_glass", "skin", "Shisha", 1000, "🔮"),
    ("skin_holo", "skin", "Golografik", 5000, "🪩"),

    ("table_green", "table", "Yashil", 0, "🟢"),
    ("table_blue", "table", "Ko'k", 300, "🔵"),
    ("table_purple", "table", "Binafsha", 300, "🟣"),
    ("table_red", "table", "Qizil", 400, "🔴"),
    ("table_black", "table", "Qora", 600, "⚫"),
    ("table_casino", "table", "Kazino", 800, "🎰"),
    ("table_gold", "table", "Oltin", 1000, "🟡"),
    ("table_ice", "table", "Muz", 1000, "❄️"),
    ("table_galaxy", "table", "Galaktika", 1400, "🌌"),
    ("table_neon", "table", "Neon", 1500, "💡"),
    ("table_lava", "table", "Lava", 1600, "🌋"),
    ("table_royal", "table", "Qirollik", 2200, "👑"),
    ("table_aurora", "table", "Shimoliy yog'du", 6000, "🌠"),
    ("table_holo", "table", "Golografik", 9000, "🪩"),

    ("frame_none", "frame", "Ramkasiz", 0, "⚪"),
    ("frame_silver", "frame", "Kumush", 300, "🥈"),
    ("frame_gold", "frame", "Oltin", 500, "🥇"),
    ("frame_heart", "frame", "Yurak", 600, "💗"),
    ("frame_neon", "frame", "Neon", 800, "💠"),
    ("frame_ice", "frame", "Muz", 900, "❄️"),
    ("frame_fire", "frame", "Olov", 1000, "🔥"),
    ("frame_rainbow", "frame", "Kamalak", 1200, "🌈"),
    ("frame_galaxy", "frame", "Galaktika", 1500, "🌌"),
    ("frame_dragon", "frame", "Ajdaho", 1800, "🐉"),
    ("frame_royal", "frame", "Qirollik", 2000, "👑"),
    ("frame_angel", "frame", "Farishta", 2500, "😇"),
    ("frame_holo", "frame", "Golografik", 7000, "🌟"),

    ("title_new", "title", "Yangi o'yinchi", 0, "🌱"),
    ("title_lucky", "title", "Omadli", 250, "🍀"),
    ("title_master", "title", "Karta ustasi", 400, "🎯"),
    ("title_flash", "title", "Chaqmoq", 600, "⚡"),
    ("title_lion", "title", "Sher", 700, "🦁"),
    ("title_king", "title", "Qirol", 800, "👑"),
    ("title_joker", "title", "Joker", 900, "🃏"),
    ("title_brain", "title", "Daho", 1000, "🧠"),
    ("title_legend", "title", "Afsona", 1500, "🔥"),
    ("title_emperor", "title", "Imperator", 2000, "💎"),
    ("title_god", "title", "Karta xudosi", 3000, "⚜️"),
    ("title_ultimate", "title", "Cheksiz", 10000, "♾️"),

    ("emoji_base", "emoji", "Asosiy", 0, "👍", ["👍", "😂", "😮", "👏", "😢", "🔥"]),
    ("emoji_fun", "emoji", "Kulgi", 300, "🤣", ["🤣", "😜", "🤪", "😎", "🥳", "😏"]),
    ("emoji_love", "emoji", "Mehr", 300, "🥰", ["❤️", "🥰", "🙏", "😍", "💋", "🫶"]),
    ("emoji_fight", "emoji", "Jang", 400, "⚔️", ["💥", "⚔️", "😈", "👊", "🔪", "💣"]),
    ("emoji_pets", "emoji", "Hayvonlar", 400, "🐱", ["🐱", "🐶", "🦁", "🐸", "🐼", "🦊"]),
    ("emoji_gift", "emoji", "Sovg'a", 600, "🎉", ["🎉", "🏆", "💎", "🎁", "🍾", "🎊"]),
    ("emoji_meme", "emoji", "Mem", 700, "🗿", ["🗿", "💀", "🤡", "😭", "🫡", "🥶"]),
    ("emoji_magic", "emoji", "Sehr", 1000, "🪄", ["🪄", "✨", "🔮", "🌈", "🦄", "🧿"]),
    ("emoji_vip", "emoji", "VIP", 1500, "👑", ["👑", "💎", "🚀", "💰", "🌟", "🥂"]),
    ("emoji_ultra", "emoji", "Ilohiy", 5000, "🪐", ["🐉", "🦄", "🔱", "🪐", "💫", "☄️"]),

    # FIT DUEL (surilish dueli) bezaklari: skelet rangi va liga qalqoni uslubi
    ("skel_mint", "skel", "Yalpiz", 0, "🟢"),
    ("skel_orange", "skel", "Apelsin", 300, "🟠"),
    ("skel_blue", "skel", "Ko'k", 400, "🔵"),
    ("skel_pink", "skel", "Pushti", 400, "🩷"),
    ("skel_gold", "skel", "Oltin", 900, "🟡"),
    ("skel_rainbow", "skel", "Kamalak", 1500, "🌈"),
    ("lg_std", "lgskin", "Oddiy", 0, "🛡"),
    ("lg_gold", "lgskin", "Oltin qalqon", 800, "🥇"),
    ("lg_neon", "lgskin", "Neon", 1200, "💜"),
    ("lg_flame", "lgskin", "Olov", 1500, "🔥"),
    ("lg_ice", "lgskin", "Muz", 1500, "🧊"),
    ("skel_red", "skel", "Qizil", 400, "🔴"),
    ("skel_purple", "skel", "Binafsha", 400, "🟣"),
    ("skel_cyan", "skel", "Havorang", 500, "🩵"),
    ("skel_lime", "skel", "Laym", 500, "🟢"),
    ("skel_white", "skel", "Oq", 600, "⚪"),
    ("skel_neon", "skel", "Neon", 1200, "💡"),
    ("skel_fire", "skel", "Alanga", 1800, "🔥"),
    ("lg_royal", "lgskin", "Qirollik", 2000, "👑"),
    ("lg_toxic", "lgskin", "Zahar", 1800, "☣️"),
    ("hero_athlete", "hero", "Sportchi", 0, "💪"),
    ("hero_karate", "hero", "Karate ustasi", 500, "🥋"),
    ("hero_ninja", "hero", "Ninja", 600, "🥷"),
    ("hero_robot", "hero", "Robot", 700, "🤖"),
    ("hero_zombie", "hero", "Zombi", 800, "🧟"),
    ("hero_wolf", "hero", "Bo'ri", 800, "🐺"),
    ("hero_pirate", "hero", "Qaroqchi", 900, "🏴‍☠️"),
    ("hero_lion", "hero", "Sher", 900, "🦁"),
    ("hero_alien", "hero", "O'zga sayyoralik", 1000, "👽"),
    ("hero_dino", "hero", "Dinozavr", 1000, "🦖"),
    ("hero_vampire", "hero", "Vampir", 1100, "🧛"),
    ("hero_mage", "hero", "Sehrgar", 1200, "🧙"),
    ("hero_dragon", "hero", "Ajdaho", 1300, "🐉"),
    ("hero_eagle", "hero", "Burgut", 1300, "🦅"),
    ("hero_tiger", "hero", "Yo'lbars", 1400, "🐯"),
    ("hero_prince", "hero", "Shahzoda", 1500, "🤴"),
    ("hero_super", "hero", "Superqahramon", 1800, "🦸"),
    ("hero_flame", "hero", "Olov ruhi", 2000, "🔥"),
    ("hero_devil", "hero", "Iblis", 2500, "😈"),
    ("hero_king", "hero", "Qirol", 3000, "👑"),
    ("hero_ghost", "hero", "Arvoh", 3500, "👻"),
    ("hero_titan", "hero", "Titan", 5000, "🗿"),
    ("arena_dark", "arena", "Tun", 0, "🌑"),
    ("arena_purple", "arena", "Binafsha", 300, "🟣"),
    ("arena_blue", "arena", "Ko'k", 400, "🔵"),
    ("arena_green", "arena", "Zumrad", 400, "🟢"),
    ("arena_red", "arena", "Qon", 500, "🔴"),
    ("arena_sunset", "arena", "Quyosh botishi", 900, "🌇"),
    ("arena_gold", "arena", "Oltin", 1000, "🟡"),
    ("arena_galaxy", "arena", "Galaktika", 1400, "🌌"),

    ("bg_purple", "bg", "Binafsha", 0, "🟣"),
    ("bg_night", "bg", "Tun", 400, "🌙"),
    ("bg_sun", "bg", "Quyosh", 400, "🌅"),
    ("bg_ocean", "bg", "Okean", 400, "🌊"),
    ("bg_rose", "bg", "Atirgul", 400, "🌹"),
    ("bg_aurora", "bg", "Shimoliy yog'du", 1000, "🌠"),
    ("bg_neon", "bg", "Neon shahar", 1200, "🌃"),
    ("bg_galaxy", "bg", "Yulduzlar", 1400, "🌌"),
    ("bg_holo", "bg", "Golografik", 6000, "🪩"),

    ("fx_none", "fx", "Effektsiz", 0, "⚪"),
    ("fx_spark", "fx", "Uchqun", 400, "✨"),
    ("fx_confetti", "fx", "Konfetti", 600, "🎊"),
    ("fx_hearts", "fx", "Yuraklar", 700, "💖"),
    ("fx_fire", "fx", "Olov", 900, "🔥"),
    ("fx_ice", "fx", "Qor", 900, "❄️"),
    ("fx_lightning", "fx", "Chaqmoq", 1500, "⚡"),
    ("fx_galaxy", "fx", "Galaktika", 2500, "🌌"),
    ("fx_holo", "fx", "Golografik", 6000, "🪩"),

    ("win_default", "win", "Oddiy", 0, "👑"),
    ("win_confetti", "win", "Konfetti yomg'iri", 500, "🎊"),
    ("win_hearts", "win", "Yuraklar", 700, "💗"),
    ("win_gold", "win", "Oltin yomg'ir", 1000, "🪙"),
    ("win_fireworks", "win", "Salyut", 1500, "🎆"),
    ("win_lightning", "win", "Chaqmoq bo'roni", 2500, "⚡"),
    ("win_holo", "win", "Golografik", 6000, "🪩"),

    ("name_default", "name", "Oddiy", 0, "🔤"),
    ("name_gold", "name", "Oltin", 400, "🥇"),
    ("name_fire", "name", "Olovli", 700, "🔥"),
    ("name_ice", "name", "Muzli", 700, "❄️"),
    ("name_neon", "name", "Neon", 1200, "💡"),
    ("name_rainbow", "name", "Kamalak", 2000, "🌈"),
    ("name_holo", "name", "Golografik", 5000, "🪩"),

    ("aura_default", "aura", "Oddiy", 0, "🟡"),
    ("aura_fire", "aura", "Olov", 600, "🔥"),
    ("aura_nature", "aura", "Tabiat", 700, "🍃"),
    ("aura_love", "aura", "Sevgi", 900, "💞"),
    ("aura_electric", "aura", "Elektr", 1200, "⚡"),
    ("aura_rainbow", "aura", "Kamalak", 1800, "🌈"),
    ("aura_void", "aura", "Bo'shliq", 3000, "🕳️"),

    ("btn_default", "btn", "Oddiy", 0, "🔴"),
    ("btn_neon", "btn", "Neon", 700, "💜"),
    ("btn_ice", "btn", "Muz", 900, "🧊"),
    ("btn_gold", "btn", "Oltin", 1000, "🥇"),
    ("btn_fire", "btn", "Olov", 1200, "🔥"),
    ("btn_holo", "btn", "Golografik", 4000, "🪩"),
]

ITEMS = [
    ("back_classic", "back", "Klassik", 0, "🎴"),
    ("back_ocean", "back", "Okean", 200, "🌊"),
    ("back_fire", "back", "Olov", 300, "🔥"),
    ("back_forest", "back", "O'rmon", 300, "🌲"),
    ("back_pink", "back", "Pushti", 400, "🌸"),
    ("back_black", "back", "Qora", 600, "🖤"),
    ("back_gold", "back", "Oltin", 800, "✨"),

    ("table_green", "table", "Yashil", 0, "🟢"),
    ("table_blue", "table", "Ko'k", 250, "🔵"),
    ("table_purple", "table", "Binafsha", 250, "🟣"),
    ("table_red", "table", "Qizil", 350, "🔴"),
    ("table_black", "table", "Qora", 500, "⚫"),
    ("table_gold", "table", "Oltin", 900, "🟡"),

    ("frame_none", "frame", "Ramkasiz", 0, "⚪"),
    ("frame_silver", "frame", "Kumush", 200, "🥈"),
    ("frame_gold", "frame", "Oltin", 300, "🥇"),
    ("frame_heart", "frame", "Yurak", 400, "💗"),
    ("frame_neon", "frame", "Neon", 600, "💠"),
    ("frame_fire", "frame", "Olov", 500, "🔥"),
    ("frame_rainbow", "frame", "Kamalak", 700, "🌈"),

    ("title_new", "title", "Yangi o'yinchi", 0, "🌱"),
    ("title_lucky", "title", "Omadli", 250, "🍀"),
    ("title_master", "title", "Karta ustasi", 300, "🎯"),
    ("title_flash", "title", "Chaqmoq", 400, "⚡"),
    ("title_king", "title", "Qirol", 500, "👑"),
    ("title_legend", "title", "Afsona", 1000, "🔥"),

    ("emoji_base", "emoji", "Asosiy", 0, "👍", ["👍", "😂", "😮", "👏"]),
    ("emoji_fun", "emoji", "Kulgi", 200, "🤣", ["🤣", "😜", "🤪", "😎"]),
    ("emoji_fight", "emoji", "Jang", 300, "⚔️", ["🔥", "💥", "⚔️", "😈"]),
    ("emoji_love", "emoji", "Mehr", 200, "🥰", ["❤️", "🥰", "🙏", "😍"]),
    ("emoji_pets", "emoji", "Hayvonlar", 300, "🐱", ["🐱", "🐶", "🦁", "🐸"]),
    ("emoji_gift", "emoji", "Sovg'a", 400, "🎉", ["🎉", "🏆", "💎", "👑"]),

    ("bg_purple", "bg", "Binafsha", 0, "🟣"),
    ("bg_night", "bg", "Tun", 300, "🌙"),
    ("bg_sun", "bg", "Quyosh", 300, "🌅"),
    ("bg_ocean", "bg", "Okean", 300, "🌊"),
    ("bg_rose", "bg", "Atirgul", 300, "🌹"),
]

ITEMS = [
    {"id": i[0], "cat": i[1], "name": i[2], "price": i[3], "icon": i[4], **({"emojis": i[5]} if len(i) > 5 else {})}
    for i in _ITEMS
]
BY_ID = {i["id"]: i for i in ITEMS}
# har kategoriyaning bepul (standart) buyumi: hamma uchun ochiq
DEFAULTS = {i["cat"]: i["id"] for i in ITEMS if i["price"] == 0}
FREE = set(DEFAULTS.values())

# sotib olingan buyumni qaytarib sotsa, narxining shuncha qismi tangaga qaytadi
SELL_RATE = 0.5


def sell_price(item: dict) -> int:
    return int(item["price"] * SELL_RATE)


# Tanga paketlari: Telegram Stars (XTR) evaziga. Sotib olingan tangalar do'konda ishlatiladi, pulga yechilmaydi.
PACKS = {
    "p15": {"stars": 15, "som": 3000, "coins": 500, "title": "Kichik"},
    "p30": {"stars": 30, "som": 6000, "coins": 1100, "title": "O'rta"},
    "p60": {"stars": 60, "som": 12000, "coins": 2400, "title": "Katta"},
    "p150": {"stars": 150, "som": 30000, "coins": 6500, "title": "Zo'r"},
    "p300": {"stars": 300, "som": 60000, "coins": 14000, "title": "Maxsus"},
}

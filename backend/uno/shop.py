"""Do'kon: tangaga sotib olinadigan bezaklar. Faqat ko'rinish, o'yin adolatiga ta'sir qilmaydi.
Rasmlari frontend/src/cosmetics.js da (id bo'yicha), bu yerda esa id, nom, narx va qoidalar."""

# kategoriya: (nomi, bitta tanlanadigan slotmi)
CATS = {
    "back": "Karta orqasi",
    "table": "Stol",
    "frame": "Avatar ramkasi",
    "title": "Unvon",
    "emoji": "Reaksiyalar",
    "bg": "Fon",
}

# (id, kategoriya, nomi, narxi, belgi/qo'shimcha)
_ITEMS = [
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

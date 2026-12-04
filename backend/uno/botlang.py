"""Bot xabarlari uch tilda: uz (asosiy), ru, en. Foydalanuvchi tili: Mini App'da tanlagani, bo'lmasa Telegram tili."""

BRAND = "Karta Jangi"
CALL = {"uz": "OXIRGI!", "ru": "ПОСЛЕДНЯЯ!", "en": "LAST!"}


def norm(code: str | None) -> str:
    c = (code or "").lower()[:2]
    return c if c in ("uz", "ru", "en") else ("uz" if not c else "en")


def lang_of(user, store=None) -> str:
    """Foydalanuvchi tili: bazada saqlangani (ilovada tanlagan), bo'lmasa Telegram tili."""
    if user is None:
        return "uz"
    saved = store.get_lang(str(user.id)) if store else None
    return saved or norm(getattr(user, "language_code", None))


T = {
    "start": {
        "uz": f"Salom! Men <b>{BRAND}</b> botman 🎴\nO'ynash, tez o'yin yoki klassik rejimda mashq qilish uchun tugmani bosing.\nQoidalar: /rules",
        "ru": f"Привет! Я бот <b>{BRAND}</b> 🎴\nНажмите кнопку, чтобы играть онлайн, быстро или потренироваться в классическом режиме.\nПравила: /rules",
        "en": f"Hi! I'm the <b>{BRAND}</b> bot 🎴\nTap the button to play online, quick match or practice in Classic mode.\nRules: /rules",
    },
    "start_ref": {
        "uz": f"Salom! Do'stingiz sizni <b>{BRAND}</b> o'yiniga taklif qildi 🎴\nBirinchi o'yiningizni tugatsangiz, <b>+{{coins}} 🪙</b> bonus olasiz.",
        "ru": f"Привет! Друг пригласил вас в игру <b>{BRAND}</b> 🎴\nЗакончите первую партию и получите бонус <b>+{{coins}} 🪙</b>.",
        "en": f"Hi! A friend invited you to <b>{BRAND}</b> 🎴\nFinish your first game and get a <b>+{{coins}} 🪙</b> bonus.",
    },
    "start_room": {
        "uz": "Xona <b>{room}</b> ga qo'shilish uchun tugmani bosing 👇",
        "ru": "Нажмите кнопку, чтобы войти в комнату <b>{room}</b> 👇",
        "en": "Tap the button to join room <b>{room}</b> 👇",
    },
    "play": {
        "uz": "Tez o'yin: 5 kishi yig'ilishi bilan boshlanadi 👇",
        "ru": "Быстрая игра: начнётся, когда соберётся 5 игроков 👇",
        "en": "Quick match: starts as soon as 5 players join 👇",
    },
    "bots": {
        "uz": "Kompyuter raqiblar bilan o'ynang 👇",
        "ru": "Играйте против компьютера 👇",
        "en": "Play against the computer 👇",
    },
    "pushup": {
        "uz": "💪 <b>Surilish dueli</b>\nKamera surilishlaringizni sanaydi. 30 soniyada «Boss»dan yoki haqiqiy raqibdan ko'proq qiling.\n⚔️ 1vs1: tez raqib qidiring yoki xona yarating va do'stni taklif qiling (tanga tikish mumkin) 👇",
        "ru": "💪 <b>Дуэль отжиманий</b>\nКамера считает ваши отжимания. За 30 секунд сделайте больше «Босса» или реального соперника.\n⚔️ 1 на 1: найдите соперника или создайте комнату и пригласите друга (можно ставить монеты) 👇",
        "en": "💪 <b>Push-up duel</b>\nThe camera counts your push-ups. Beat the Boss or a real player in 30 seconds.\n⚔️ 1vs1: find an opponent or create a room and invite a friend (you can stake coins) 👇",
    },
    "fallback": {
        "uz": "O'ynash uchun tugmani bosing 👇 (yordam: /help)",
        "ru": "Нажмите кнопку, чтобы играть 👇 (помощь: /help)",
        "en": "Tap the button to play 👇 (help: /help)",
    },
    "btn_play": {"uz": "🎴 O'ynash", "ru": "🎴 Играть", "en": "🎴 Play"},
    "btn_quick": {"uz": "⚡ Tez o'yin", "ru": "⚡ Быстрая игра", "en": "⚡ Quick match"},
    "btn_classic": {"uz": "🎴 Klassik", "ru": "🎴 Классика", "en": "🎴 Classic"},
    "btn_pushup": {"uz": "💪 Surilish dueli", "ru": "💪 Дуэль отжиманий", "en": "💪 Push-up duel"},
    "sub_text": {
        "uz": "O'ynash uchun avval quyidagi kanallarga obuna bo'ling, so'ng «✅ Tekshirish» tugmasini bosing 👇",
        "ru": "Чтобы играть, сначала подпишитесь на каналы ниже, затем нажмите «✅ Проверить» 👇",
        "en": "To play, first subscribe to the channels below, then tap “✅ Check” 👇",
    },
    "btn_check": {"uz": "✅ Tekshirish", "ru": "✅ Проверить", "en": "✅ Check"},
    "sub_missing": {"uz": "Hali hamma kanalga obuna bo'lmagansiz", "ru": "Вы ещё не подписались на все каналы", "en": "You haven't subscribed to all channels yet"},
    "sub_ok": {"uz": "✅ Rahmat! Endi o'ynashingiz mumkin 👇", "ru": "✅ Спасибо! Теперь можно играть 👇", "en": "✅ Thanks! You can play now 👇"},
    "paid_ok": {
        "uz": "✅ Rahmat! Hisobingizga <b>+{coins} 🪙</b> qo'shildi. Do'konda ishlating 🛍",
        "ru": "✅ Спасибо! На ваш счёт зачислено <b>+{coins} 🪙</b>. Тратьте в магазине 🛍",
        "en": "✅ Thank you! <b>+{coins} 🪙</b> added to your balance. Spend them in the shop 🛍",
    },
    "paid_err": {
        "uz": "To'lov qabul qilindi, lekin tanga berishda xato bo'ldi. Adminga yozing, albatta hal qilinadi.",
        "ru": "Платёж получен, но при зачислении монет произошла ошибка. Напишите администратору, мы обязательно решим.",
        "en": "Payment received, but crediting the coins failed. Contact the admin and we will fix it.",
    },
    "wd_paid": {
        "uz": "✅ Pul yechish so'rovingiz #{id} to'landi: <b>{som} so'm</b>. Rahmat!",
        "ru": "✅ Ваша заявка на вывод #{id} выплачена: <b>{som} сум</b>. Спасибо!",
        "en": "✅ Your withdrawal request #{id} has been paid: <b>{som} UZS</b>. Thank you!",
    },
    "wd_rejected": {
        "uz": "❌ So'rovingiz #{id} rad etildi, {coins} tanga hisobingizga qaytarildi.",
        "ru": "❌ Заявка #{id} отклонена, {coins} монет возвращены на ваш счёт.",
        "en": "❌ Request #{id} was rejected, {coins} coins were returned to your balance.",
    },
    "wd_receipt": {
        "uz": "🧾 To'lov cheki (so'rov #{id})",
        "ru": "🧾 Чек выплаты (заявка #{id})",
        "en": "🧾 Payment receipt (request #{id})",
    },
    "help_prompt": {
        "uz": "💬 Muammo yoki savol bo'lsa, shunday yozing:\n<code>/yordam to'lov qilgandim, tanga kelmadi</code>\nXabaringiz adminga ID'ingiz bilan boradi va javob shu yerga keladi.",
        "ru": "💬 Если есть проблема или вопрос, напишите так:\n<code>/yordam я оплатил, монеты не пришли</code>\nСообщение уйдёт администратору вместе с вашим ID, ответ придёт сюда.",
        "en": "💬 If you have a problem or question, write like this:\n<code>/yordam I paid but the coins didn't arrive</code>\nYour message goes to the admin with your ID and the reply comes here.",
    },
    "help_sent": {
        "uz": "✅ Xabaringiz adminga yuborildi. Javob shu yerga keladi.",
        "ru": "✅ Сообщение отправлено администратору. Ответ придёт сюда.",
        "en": "✅ Your message was sent to the admin. The reply will come here.",
    },
    "help_wait": {
        "uz": "Iltimos, biroz kuting: oldingi xabaringiz yuborilgan.",
        "ru": "Пожалуйста, подождите: предыдущее сообщение уже отправлено.",
        "en": "Please wait a bit: your previous message was already sent.",
    },
    "support_reply": {
        "uz": "💬 <b>Admin javobi:</b>\n{text}",
        "ru": "💬 <b>Ответ администратора:</b>\n{text}",
        "en": "💬 <b>Admin reply:</b>\n{text}",
    },
    "vip_ok": {
        "uz": "👑 <b>VIP faollashdi!</b> 30 kun: kunlik bonus x2, g'ildirakda 2 ta urinish.",
        "ru": "👑 <b>VIP активирован!</b> 30 дней: ежедневный бонус x2, 2 попытки колеса.",
        "en": "👑 <b>VIP activated!</b> 30 days: daily bonus x2, 2 wheel spins a day.",
    },
    "remind": {
        "uz": "🎁 Kunlik bonus sizni kutmoqda! Kirib oling, qo'shimcha topshiriqlar ham bor 👇",
        "ru": "🎁 Ежедневный бонус ждёт вас! Заходите и забирайте, есть и задания 👇",
        "en": "🎁 Your daily bonus is waiting! Come grab it, there are tasks too 👇",
    },
    "remind_off": {
        "uz": "🔕 Eslatmalar o'chirildi. Qayta yoqish: /eslatma",
        "ru": "🔕 Напоминания отключены. Включить снова: /eslatma",
        "en": "🔕 Reminders turned off. Turn them on again: /eslatma",
    },
    "remind_on": {
        "uz": "🔔 Eslatmalar yoqildi. O'chirish: /eslatma",
        "ru": "🔔 Напоминания включены. Отключить: /eslatma",
        "en": "🔔 Reminders turned on. Turn off: /eslatma",
    },
    "season_prize": {
        "uz": "🏆 <b>Sezon g'olibi!</b> Siz {place}-o'rinni egalladingiz: <b>+{coins} 🪙</b> hisobingizga qo'shildi. Tabriklaymiz!",
        "ru": "🏆 <b>Победитель сезона!</b> Вы заняли {place}-е место: <b>+{coins} 🪙</b> зачислено. Поздравляем!",
        "en": "🏆 <b>Season winner!</b> You took place #{place}: <b>+{coins} 🪙</b> added to your balance. Congratulations!",
    },
    "tp_got": {
        "uz": "✅ Chek qabul qilindi (#{id}). Admin tekshirib, tangani qo'shadi. Natija haqida xabar beramiz.",
        "ru": "✅ Чек получен (#{id}). Администратор проверит и зачислит монеты. Мы сообщим о результате.",
        "en": "✅ Receipt received (#{id}). The admin will check it and add your coins. We'll let you know.",
    },
    "tp_none": {
        "uz": "Avval ilovada «Tanga olish» → paket → «Kartaga o'tkazish» ni tanlang, so'ng chekni shu yerga yuboring.",
        "ru": "Сначала в приложении выберите «Купить монеты» → пакет → «Перевод на карту», затем отправьте чек сюда.",
        "en": "First pick “Buy coins” → a pack → “Card transfer” in the app, then send the receipt here.",
    },
    "tp_ok": {
        "uz": "✅ To'lovingiz #{id} tasdiqlandi: <b>+{coins} 🪙</b> hisobingizga qo'shildi. Do'konda ishlating 🛍",
        "ru": "✅ Ваш платёж #{id} подтверждён: <b>+{coins} 🪙</b> зачислено. Тратьте в магазине 🛍",
        "en": "✅ Your payment #{id} is confirmed: <b>+{coins} 🪙</b> added. Spend them in the shop 🛍",
    },
    "tp_no": {
        "uz": "❌ To'lovingiz #{id} tasdiqlanmadi. Savol bo'lsa, adminga yozing.",
        "ru": "❌ Платёж #{id} не подтверждён. Если есть вопросы, напишите администратору.",
        "en": "❌ Payment #{id} was not confirmed. Contact the admin if you have questions.",
    },
    "rules": {
        "uz": None,
        "ru": (f"<b>Правила {BRAND}</b>\n"
               "• Цель: первым избавиться от всех карт на руках.\n"
               "• Карта должна совпадать с верхней по цвету, числу или знаку. Нет подходящей — берёте одну из колоды.\n"
               "• <b>Skip</b> пропускает ход следующего, <b>Reverse</b> меняет направление, <b>+2</b> заставляет следующего взять 2 карты.\n"
               "• <b>Wild</b> меняет цвет. <b>+4</b> даёт следующему 4 карты, его можно сыграть, только если нет карты текущего цвета.\n"
               f"• Когда остаётся одна карта, нажмите <b>{CALL['ru']}</b>. Если не нажали и соперник поймал — берёте 2 карты.\n"
               "• Если на руках несколько карт одного значения (например, три «7», две «+2» или «+4»), их можно сыграть за один ход: две Skip пропускают двух игроков, три +2 дают следующему 6 карт.\n"
               "• На ход даётся 40 секунд. При задержке за вас сходят автоматически."),
        "en": (f"<b>{BRAND} rules</b>\n"
               "• Goal: be the first to get rid of all your cards.\n"
               "• Your card must match the top card by colour, number or symbol. No match — draw one card from the deck.\n"
               "• <b>Skip</b> skips the next player, <b>Reverse</b> flips direction, <b>+2</b> makes the next player draw 2.\n"
               "• <b>Wild</b> changes the colour. <b>+4</b> makes the next player draw 4; you may play it only if you hold no card of the current colour.\n"
               f"• With one card left press <b>{CALL['en']}</b>. If you forget and an opponent catches you, you draw 2 cards.\n"
               "• If you hold several cards of the same value (e.g. three “7”s, two “+2”s or “+4”s), you can play them all in one turn: two Skips skip two players, three +2s make the next player draw 6.\n"
               "• Each turn is 40 seconds. If you're too slow, a move is made for you automatically."),
    },
    "help": {
        "uz": None,
        "ru": (f"Я бот <b>{BRAND}</b> 🎴\n\n"
               "/start: начать игру\n"
               "/play: быстрая игра с другими людьми (начнётся при 5 игроках)\n"
               "/bots: играть против компьютера\n"
               "/rules: правила игры\n"
               "/maxfiylik: о ваших данных\n\n"
               "Чтобы играть с друзьями: «Играть» → «Создать комнату» → отправьте код или ссылку."),
        "en": (f"I'm the <b>{BRAND}</b> bot 🎴\n\n"
               "/start: start playing\n"
               "/play: quick match with other people (starts at 5 players)\n"
               "/bots: play against the computer\n"
               "/rules: game rules\n"
               "/maxfiylik: about your data\n\n"
               "To play with friends: “Play” → “Create room” → send the code or the link."),
    },
    "privacy": {
        "uz": None,
        "ru": (f"<b>{BRAND}: конфиденциальность</b>\n"
               "• Мы храним: Telegram ID, имя, ссылку на фото профиля, статистику игр (победы, монеты, уровень) и ссылку, по которой вы пришли.\n"
               "• Цель: работа игры, рейтинг и награды, улучшение бота. Данные не продаются и не передаются третьим лицам для рекламы.\n"
               "• Данные хранятся на нашем сервере (проходят через Telegram и хостинг-провайдера).\n"
               "• Удаление: попросите удалить данные, администратор удалит их в течение 7 дней (ваш ID: /id).\n"
               "• В игровых комнатах ваше имя и фото видны другим игрокам этой комнаты."),
        "en": (f"<b>{BRAND}: privacy</b>\n"
               "• We store: your Telegram ID, name, profile photo link, game stats (wins, coins, level) and the link you came from.\n"
               "• Purpose: running the game, ranking and rewards, improving the bot. Data is not sold or shared with third parties for ads.\n"
               "• Data is stored on our server (passes through Telegram and the hosting provider).\n"
               "• Deletion: ask us to delete your data, the admin removes it within 7 days (your ID: /id).\n"
               "• In game rooms your name and photo are visible to the other players in that room."),
    },
}


def tr(key: str, lang: str, **kw) -> str:
    row = T[key]
    s = row.get(lang) or row["uz"]
    return s.format(**kw) if kw else s

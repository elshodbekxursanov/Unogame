"""Kunlik bonus eslatmasi: har kuni 10:00–21:00 (O'zbekiston vaqti) orasida, bonusini hali olmagan va kamida bir marta o'ynagan
foydalanuvchilarga kuniga bir marta yoziladi. /eslatma bilan o'chirsa bo'ladi; botni to'xtatganlarga qayta yozilmaydi."""
import asyncio
import logging
import time

from uno.botlang import tr

log = logging.getLogger("reminders")


async def reminder_loop(bot, store, webapp_kb):
    from aiogram.exceptions import TelegramForbiddenError
    while True:
        try:
            hour = time.gmtime(time.time() + 5 * 3600).tm_hour
            if 10 <= hour < 21:
                for u in store.reminder_candidates(limit=60):
                    try:
                        await bot.send_message(int(u["id"]), tr("remind", u["lang"]), reply_markup=webapp_kb(lang=u["lang"]))
                        store.mark_reminded(u["id"])
                    except TelegramForbiddenError:      # botni to'xtatgan: boshqa yozmaymiz
                        store.mark_reminded(u["id"], off=True)
                    except Exception:
                        log.warning("eslatma yuborilmadi: %s", u["id"])
                        store.mark_reminded(u["id"])    # bugun qayta urinmaymiz
                    await asyncio.sleep(0.1)            # Telegram limitiga tushmaslik uchun
        except Exception:
            log.exception("eslatma sikli")
        await asyncio.sleep(900)

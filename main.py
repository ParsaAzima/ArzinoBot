
import asyncio
import logging
from contextlib import suppress

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ParseMode

from api import api
from config import settings
from handlers.routes import router
from market_card import market_card_renderer
from telegram_session import ArzinoAiohttpSession


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

session = ArzinoAiohttpSession(
    api=TelegramAPIServer.from_base(settings.telegram_api_base_url)
)


async def main():

    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is missing!")

    dp = Dispatcher()
    dp.include_router(router)
    api.set_refresh_callback(market_card_renderer.prepare)

    refresh_task = None

    try:
        async with Bot(
            token=settings.bot_token,
            session=session,
            default=DefaultBotProperties(
                parse_mode=ParseMode.HTML
            )
        ) as bot:
            refresh_task = asyncio.create_task(
                api.refresh_periodically()
            )

            await dp.start_polling(
                bot,
                handle_signals=False,
                allowed_updates=dp.resolve_used_update_types(),
            )

    finally:
        if refresh_task:
            refresh_task.cancel()
            with suppress(asyncio.CancelledError):
                await refresh_task
        await api.close()
        await market_card_renderer.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Bot stopped by user.")

from mimetypes import guess_type

from aiohttp import FormData
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.methods import TelegramMethod
from aiogram.types import InputFile


class ArzinoAiohttpSession(AiohttpSession):
    def build_form_data(self, bot: Bot, method: TelegramMethod) -> FormData:
        photo = getattr(method, "photo", None)
        if method.__api_method__ != "sendPhoto" or not isinstance(photo, InputFile):
            return super().build_form_data(bot, method)

        form = FormData(quote_fields=False)
        for key, value in method.model_dump(warnings=False).items():
            if key == "photo":
                continue
            value = self.prepare_value(value, bot=bot, files={})
            if value:
                form.add_field(key, value)
        filename = photo.filename or "photo"
        form.add_field(
            "photo",
            photo.read(bot),
            filename=filename,
            content_type=guess_type(filename)[0] or "application/octet-stream",
        )
        return form

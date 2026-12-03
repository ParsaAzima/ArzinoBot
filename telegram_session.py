from mimetypes import guess_type

from aiohttp import FormData
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.methods import TelegramMethod
from aiogram.types import InputFile


class ArzinoAiohttpSession(AiohttpSession):
    def build_form_data(self, bot: Bot, method: TelegramMethod) -> FormData:
        file_field = {
            "sendPhoto": "photo",
            "sendDocument": "document",
        }.get(method.__api_method__)
        upload = getattr(method, file_field, None) if file_field else None
        if file_field is None or not isinstance(upload, InputFile):
            return super().build_form_data(bot, method)

        form = FormData(quote_fields=False)
        for key, value in method.model_dump(warnings=False).items():
            if key == file_field:
                continue
            value = self.prepare_value(value, bot=bot, files={})
            if value:
                form.add_field(key, value)
        filename = upload.filename or file_field
        form.add_field(
            file_field,
            upload.read(bot),
            filename=filename,
            content_type=guess_type(filename)[0] or "application/octet-stream",
        )
        return form

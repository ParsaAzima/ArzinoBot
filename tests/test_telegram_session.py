import unittest

from aiogram import Bot
from aiogram.methods import SendDocument, SendPhoto
from aiogram.types import BufferedInputFile

from telegram_session import ArzinoAiohttpSession


class TelegramSessionTests(unittest.IsolatedAsyncioTestCase):
    async def test_send_photo_uses_photo_as_the_multipart_file_field(self):
        session = ArzinoAiohttpSession()
        bot = Bot("123456:TEST", session=session)
        try:
            form = session.build_form_data(
                bot,
                SendPhoto(
                    chat_id=123,
                    photo=BufferedInputFile(b"png-bytes", filename="market.png"),
                    caption="Market",
                ),
            )

            self.assertTrue(form.is_multipart)
            self.assertEqual(form._fields[-1][0]["name"], "photo")
            self.assertEqual(form._fields[-1][0]["filename"], "market.png")
            self.assertFalse(any(
                field[0]["name"] == "photo" and isinstance(field[1], str)
                for field in form._fields
            ))
        finally:
            await session.close()

    async def test_send_document_uses_document_as_the_multipart_file_field(self):
        session = ArzinoAiohttpSession()
        bot = Bot("123456:TEST", session=session)
        try:
            form = session.build_form_data(
                bot,
                SendDocument(
                    chat_id=123,
                    document=BufferedInputFile(b"json-data", filename="rates.json"),
                    caption="JSON export",
                ),
            )

            self.assertTrue(form.is_multipart)
            self.assertEqual(form._fields[-1][0]["name"], "document")
            self.assertEqual(form._fields[-1][0]["filename"], "rates.json")
            self.assertFalse(any(
                field[0]["name"] == "document" and isinstance(field[1], str)
                for field in form._fields
            ))
        finally:
            await session.close()


if __name__ == "__main__":
    unittest.main()

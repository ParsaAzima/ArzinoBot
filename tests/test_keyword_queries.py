import unittest
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import SendPhoto

from handlers import routes
import localization
from formatters import rates_text, name_of
from ui import main_menu, back_menu, rates_keyboard, image_mode_keyboard, help_keyboard, item_keyboard, language_keyboard, settings_keyboard, CATEGORY_IDS


ITEMS = [
    {"id": "usd", "price": 420000, "unit": "IRT", "change_pct": 1.2},
    {"id": "eur", "price": 500000, "unit": "IRT", "change_pct": -0.5},
]


class FakeMessage:
    def __init__(self, text, from_user=None, chat_type="private"):
        self.text = text
        self.from_user = from_user
        self.chat = SimpleNamespace(type=chat_type)
        self.responses = []
        self.photos = []

    async def reply(self, text, **kwargs):
        self.responses.append((text, kwargs))

    async def answer(self, text, **kwargs):
        self.responses.append((text, kwargs))

    async def answer_photo(self, photo, **kwargs):
        self.photos.append((photo, kwargs))


class FakeCallback:
    def __init__(self):
        self.message = SimpleNamespace(
            edit_text=AsyncMock(),
            edit_media=AsyncMock(),
            edit_caption=AsyncMock(),
            answer=AsyncMock(),
            answer_photo=AsyncMock(),
            answer_document=AsyncMock(),
            message_id=100,
            photo=None,
            chat=SimpleNamespace(id=12),
            delete=AsyncMock(),
        )
        self.from_user = SimpleNamespace(id=12)
        self.answer = AsyncMock()
        self.data = "image:currency"
        self.bot = SimpleNamespace(edit_message_text=AsyncMock(), send_message=AsyncMock())


class KeywordQueryTests(unittest.IsolatedAsyncioTestCase):
    @patch.object(routes, "language_for", return_value="en")
    async def test_back_edits_current_message_instead_of_sending_another(self, _language_for):
        callback = FakeCallback()

        await routes.go_home(callback)

        callback.message.edit_text.assert_awaited_once()
        callback.message.answer.assert_not_awaited()

    @patch.object(routes, "language_for", return_value="fa")
    @patch.object(routes, "get_image_theme", return_value="light")
    @patch.object(routes, "set_image_theme")
    async def test_settings_toggle_persists_dark_theme_in_place(self, set_theme, _get_theme, _language_for):
        callback = FakeCallback()
        callback.data = "settings:theme"

        await routes.toggle_image_theme(callback)

        set_theme.assert_called_once_with(12, "dark")
        self.assertIn("تیره", callback.message.edit_text.await_args.args[0])
        self.assertEqual(
            callback.message.edit_text.await_args.kwargs["reply_markup"].inline_keyboard[0][0].callback_data,
            "settings:theme",
        )
        callback.message.answer.assert_not_awaited()

    def test_submenus_use_back_action_to_home(self):
        self.assertEqual(back_menu().inline_keyboard[0][0].text, "ʙᴀᴄᴋ")
        self.assertEqual(back_menu().inline_keyboard[0][0].callback_data, "home")
        self.assertEqual(item_keyboard("usd").inline_keyboard[-1][-1].callback_data, "home")
        self.assertEqual(help_keyboard(1).inline_keyboard[-1][0].callback_data, "home")
        self.assertEqual(
            [button.callback_data for button in rates_keyboard("en", "currency").inline_keyboard[0]],
            ["view:currency:text", "view:currency:image", "view:currency:both"],
        )
        self.assertEqual(
            [button.callback_data for button in rates_keyboard("en", "currency").inline_keyboard[1]],
            ["export:json:currency", "export:md:currency", "export:csv:currency"],
        )
        self.assertEqual(
            [button.callback_data for button in image_mode_keyboard("currency", "rates-123", "en").inline_keyboard[1]],
            ["export:json:currency", "export:md:currency", "export:csv:currency"],
        )
        self.assertEqual(
            main_menu().inline_keyboard[-1][0].url,
            "https://github.com/ParsaAzima/ArzinoBot",
        )
        self.assertEqual(len(main_menu(compact=True).inline_keyboard), 2)
        compact_rates = rates_keyboard("en", "currency", compact=True)
        self.assertEqual(len(compact_rates.inline_keyboard), 1)
        self.assertEqual(
            [button.callback_data for button in compact_rates.inline_keyboard[0]],
            ["view:currency:text", "view:currency:image", "view:currency:both"],
        )
        compact_image = image_mode_keyboard("currency", "rates-123", "en", compact=True)
        self.assertEqual(len(compact_image.inline_keyboard), 1)
        self.assertEqual(
            [button.callback_data for button in compact_image.inline_keyboard[0]],
            [
                "view:currency:text:rates-123",
                "view:currency:image:rates-123",
                "view:currency:both:rates-123",
            ],
        )

    def test_all_inline_buttons_have_supported_styles(self):
        keyboards = (
            main_menu(),
            back_menu(),
            rates_keyboard(),
            image_mode_keyboard("all", "home-123"),
            item_keyboard("usd"),
            help_keyboard(2),
            language_keyboard(),
            settings_keyboard("en", "dark"),
        )
        for keyboard in keyboards:
            for row in keyboard.inline_keyboard:
                for button in row:
                    self.assertIn(button.style, {"primary", "success", "danger"})

    def test_no_emojis_are_used_in_menus_or_asset_names(self):
        keyboards = (
            main_menu(),
            back_menu(),
            rates_keyboard(),
            item_keyboard("usd"),
            help_keyboard(2),
            language_keyboard(),
            settings_keyboard("en", "dark"),
        )
        emoji_pattern = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]")
        for keyboard in keyboards:
            for row in keyboard.inline_keyboard:
                for button in row:
                    self.assertIsNone(button.icon_custom_emoji_id)
                    self.assertIsNone(emoji_pattern.search(button.text))

        for item_ids in CATEGORY_IDS.values():
            for item_id in item_ids:
                for language in ("en", "fa"):
                    self.assertIsNone(emoji_pattern.search(name_of({"id": item_id}, language)))

    @patch.object(routes, "get_saved_user_language", return_value=None)
    async def test_start_asks_for_language_before_welcome(self, _get_saved_language):
        message = FakeMessage("/start", from_user=SimpleNamespace(id=12))

        await routes.start(message)

        text, options = message.responses[0]
        self.assertIn("Choose your language", text)
        self.assertIn("زبان را انتخاب کنید", text)
        self.assertEqual(options["reply_markup"].inline_keyboard[0][0].callback_data, "lang:en")

    @patch.object(routes, "get_saved_user_language", return_value=None)
    async def test_group_start_uses_a_compact_market_menu(self, _get_saved_language):
        message = FakeMessage(
            "/start",
            from_user=SimpleNamespace(id=12, language_code="en"),
            chat_type="group",
        )

        await routes.start(message)

        self.assertEqual(len(message.responses), 1)
        markup = message.responses[0][1]["reply_markup"]
        self.assertEqual(len(markup.inline_keyboard), 2)
        callbacks = [button.callback_data for row in markup.inline_keyboard for button in row]
        self.assertEqual(callbacks, ["rates:all", "view:all:image:home"])

    def test_welcome_and_help_pages(self):
        welcome = routes.welcome_text()
        self.assertIn("ᴄʀᴇᴀᴛᴇᴅ ʙʏ ᴘᴀʀꜱᴀ ᴀᴢɪᴍᴀ", welcome)
        self.assertNotIn("━━━━━━━━", welcome)
        for page in (1, 2, 3):
            self.assertIn(f"{page}/3", routes.help_page_text(page))

    def test_persian_rate_format_and_persisted_language(self):
        rendered = rates_text(ITEMS[:1], language="fa")
        self.assertIn("دلار آمریکا", rendered)
        self.assertIn("۴۲۰٬۰۰۰", rendered)
        self.assertIn("سازنده: پارسا عظیما", rendered)
        self.assertIn("قیمت‌ها به تومان هستند", rendered)
        self.assertTrue(name_of(ITEMS[0], "fa").startswith("\u200f"))
        with TemporaryDirectory() as directory:
            path = Path(directory) / "languages.sqlite3"
            with patch.object(localization, "DATABASE_PATH", path):
                self.assertEqual(localization.get_user_language(23, "fa-IR"), "fa")
                localization.set_user_language(23, "en")
                self.assertEqual(localization.get_user_language(23, "fa"), "en")
                self.assertEqual(localization.get_image_theme(23), "light")
                localization.set_image_theme(23, "dark")
                self.assertEqual(localization.get_image_theme(23), "dark")
        self.assertIn("قیمت‌های لحظه‌ای", main_menu("fa").inline_keyboard[0][0].text)

    def test_persian_price_query_finds_multiple_assets(self):
        query = routes.normalize_query("قیمت دلار یا یورو")
        found = routes.find_assets(query, ITEMS)
        self.assertEqual([item["id"] for item in found], ["usd", "eur"])
        self.assertEqual(routes.scope_for_items(found), "set-usd,eur")
        selected, title = routes.snapshot_for_scope({"items": ITEMS}, "set-usd,eur", "fa")
        self.assertEqual([item["id"] for item in selected], ["usd", "eur"])
        self.assertEqual(title, "Requested Prices")

    @patch.object(routes.api, "get_all", new_callable=AsyncMock)
    async def test_persian_conversion_uses_toman_price(self, get_all):
        get_all.return_value = {"items": ITEMS}
        message = FakeMessage("۱۰ دلار تبدیل کنه به تومان")

        await routes.keyword_query(message)

        self.assertTrue(any("4,200,000" in response[0] for response in message.responses))
        self.assertEqual(len(message.photos), 0)

    @patch.object(routes.api, "get_all", new_callable=AsyncMock)
    async def test_ordinary_group_chat_is_ignored(self, get_all):
        message = FakeMessage("hello everyone", chat_type="group")

        await routes.keyword_query(message)

        get_all.assert_not_awaited()
        self.assertEqual(message.responses, [])

    @patch.object(routes.api, "get_all", new_callable=AsyncMock, return_value={"items": ITEMS})
    async def test_group_price_reply_is_one_summary_with_only_view_buttons(self, _get_all):
        message = FakeMessage("price dollar", chat_type="supergroup")

        await routes.keyword_query(message)

        self.assertEqual(len(message.responses), 1)
        _, options = message.responses[0]
        rows = options["reply_markup"].inline_keyboard
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            [button.callback_data for button in rows[0]],
            ["view:item-usd:text", "view:item-usd:image", "view:item-usd:both"],
        )

    @patch.object(routes, "language_for", return_value="en")
    @patch.object(routes, "get_image_theme", return_value="dark")
    @patch.object(routes.market_card_renderer, "get_image", new_callable=AsyncMock, return_value=b"png")
    @patch.object(routes.api, "get_all", new_callable=AsyncMock)
    async def test_market_view_sends_cached_image_without_a_second_text_message(self, get_all, get_image, _get_theme, _language_for):
        get_all.return_value = {
            "items": [
                {"id": "usd", "price": 420000, "unit": "IRT", "change_pct": 1.2},
                {"id": "btc", "price": 65000, "unit": "USD", "change_pct": -0.5},
            ]
        }
        callback = FakeCallback()
        callback.data = "view:currency:image"

        await routes.market_view_callback(callback)

        get_image.assert_awaited_once_with(get_all.return_value["items"][:1], "en", "Currencies", "dark")
        callback.message.answer_photo.assert_awaited_once()
        callback.message.delete.assert_awaited_once()
        self.assertEqual(callback.message.answer_photo.await_args.kwargs["reply_markup"].inline_keyboard[-1][0].callback_data,
                         "view:currency:text:rates-100")
        callback.message.edit_text.assert_not_awaited()
        callback.message.answer.assert_not_awaited()

    @patch.object(routes, "language_for", return_value="en")
    @patch.object(routes.api, "get_all", new_callable=AsyncMock)
    async def test_text_mode_edits_the_current_message(self, get_all, _language_for):
        get_all.return_value = {"items": ITEMS}
        callback = FakeCallback()
        callback.data = "view:currency:text"

        await routes.market_view_callback(callback)

        self.assertIn(localization.translate("Prices are shown in Toman", "en"), callback.message.edit_text.await_args.args[0])
        callback.message.answer_photo.assert_not_awaited()
        callback.message.answer.assert_not_awaited()

    @patch.object(routes, "language_for", return_value="en")
    async def test_back_from_photo_replaces_it_without_duplicate_content(self, _language_for):
        callback = FakeCallback()
        callback.message.photo = [object()]
        callback.data = "view:all:text:home-77"

        await routes.market_view_callback(callback)

        callback.message.delete.assert_awaited_once()
        callback.bot.send_message.assert_awaited_once()
        self.assertEqual(callback.bot.send_message.await_args.kwargs["chat_id"], 12)
        callback.message.answer.assert_not_awaited()

    @patch.object(routes, "language_for", return_value="en")
    @patch.object(routes.api, "get_all", new_callable=AsyncMock, return_value={"items": ITEMS})
    async def test_returning_to_rates_replaces_photo_with_one_text_message(self, get_all, _language_for):
        callback = FakeCallback()
        callback.message.photo = [object()]
        callback.data = "view:currency:text:rates-77"

        await routes.market_view_callback(callback)

        get_all.assert_awaited_once()
        callback.bot.send_message.assert_awaited_once()
        self.assertEqual(
            callback.bot.send_message.await_args.kwargs["text"],
            rates_text(ITEMS, "Currencies", "en"),
        )
        callback.message.delete.assert_awaited_once()
        callback.message.answer.assert_not_awaited()

    @patch.object(routes, "language_for", return_value="en")
    @patch.object(routes.api, "get_all", new_callable=AsyncMock, return_value={"items": ITEMS})
    async def test_export_button_sends_requested_download(self, get_all, _language_for):
        callback = FakeCallback()
        callback.data = "export:csv:currency"

        await routes.export_rates_callback(callback)

        get_all.assert_awaited_once()
        callback.message.answer_document.assert_awaited_once()
        exported_file = callback.message.answer_document.await_args.args[0]
        self.assertEqual(exported_file.filename, "arzino-currency.csv")
        self.assertIn(b"usd", exported_file.data)
        callback.answer.assert_awaited_once()

    @patch.object(routes, "language_for", return_value="en")
    async def test_export_callback_is_blocked_in_group(self, _language_for):
        callback = FakeCallback()
        callback.message.chat.type = "group"
        callback.data = "export:json:all"

        await routes.export_rates_callback(callback)

        callback.answer.assert_awaited_once_with(
            localization.translate("Exports are only available in private chat.", "en"),
            show_alert=True,
        )
        callback.message.answer_document.assert_not_awaited()

    @patch.object(routes, "language_for", return_value="en")
    @patch.object(routes, "get_image_theme", return_value="light")
    @patch.object(routes.market_card_renderer, "get_image", new_callable=AsyncMock, return_value=b"png")
    @patch.object(routes.api, "get_all", new_callable=AsyncMock, return_value={"items": ITEMS})
    async def test_unchanged_photo_is_not_reported_as_image_creation_failure(
        self,
        _get_all,
        _get_image,
        _get_theme,
        _language_for,
    ):
        callback = FakeCallback()
        callback.message.photo = [object()]
        callback.data = "view:currency:image"
        callback.message.edit_media.side_effect = TelegramBadRequest(
            method=SendPhoto(chat_id=12, photo="file-id"),
            message="message is not modified",
        )

        await routes.market_view_callback(callback)

        callback.answer.assert_awaited_once()
        callback.message.edit_caption.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()

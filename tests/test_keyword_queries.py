import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from handlers import routes
import localization
from formatters import rates_text, name_of
from ui import main_menu, back_menu, help_keyboard, item_keyboard, language_keyboard


ITEMS = [
    {"id": "usd", "price": 420000, "unit": "IRT", "change_pct": 1.2},
    {"id": "eur", "price": 500000, "unit": "IRT", "change_pct": -0.5},
]


class FakeMessage:
    def __init__(self, text, from_user=None):
        self.text = text
        self.from_user = from_user
        self.responses = []

    async def reply(self, text, **kwargs):
        self.responses.append((text, kwargs))

    async def answer(self, text, **kwargs):
        self.responses.append((text, kwargs))


class FakeCallback:
    def __init__(self):
        self.message = SimpleNamespace(edit_text=AsyncMock(), answer=AsyncMock())
        self.from_user = SimpleNamespace(id=12)
        self.answer = AsyncMock()


class KeywordQueryTests(unittest.IsolatedAsyncioTestCase):
    @patch.object(routes, "language_for", return_value="en")
    async def test_back_edits_current_message_instead_of_sending_another(self, _language_for):
        callback = FakeCallback()

        await routes.go_home(callback)

        callback.message.edit_text.assert_awaited_once()
        callback.message.answer.assert_not_awaited()

    def test_submenus_use_back_action_to_home(self):
        self.assertEqual(back_menu().inline_keyboard[0][0].text, "ʙᴀᴄᴋ")
        self.assertEqual(back_menu().inline_keyboard[0][0].callback_data, "home")
        self.assertEqual(item_keyboard("usd").inline_keyboard[-1][-1].callback_data, "home")
        self.assertEqual(help_keyboard(1).inline_keyboard[-1][0].callback_data, "home")

    def test_all_inline_buttons_have_supported_styles(self):
        keyboards = (
            main_menu(),
            back_menu(),
            item_keyboard("usd"),
            help_keyboard(2),
            language_keyboard(),
        )
        for keyboard in keyboards:
            for row in keyboard.inline_keyboard:
                for button in row:
                    self.assertIn(button.style, {"primary", "success", "danger"})

    def test_menu_uses_a_few_relevant_standard_emojis(self):
        buttons = [button for row in main_menu().inline_keyboard for button in row]
        labels = {button.callback_data: button.text for button in buttons}
        self.assertIn("📊", labels["rates:all"])
        self.assertIn("💱", labels["cat:currency"])
        self.assertIn("🔎", labels["search"])
        self.assertTrue(all(button.icon_custom_emoji_id is None for button in buttons))

    @patch.object(routes, "get_saved_user_language", return_value=None)
    async def test_start_asks_for_language_before_welcome(self, _get_saved_language):
        message = FakeMessage("/start", from_user=SimpleNamespace(id=12))

        await routes.start(message)

        text, options = message.responses[0]
        self.assertIn("Choose your language", text)
        self.assertIn("زبان را انتخاب کنید", text)
        self.assertEqual(options["reply_markup"].inline_keyboard[0][0].callback_data, "lang:en")

    def test_welcome_and_help_pages(self):
        welcome = routes.welcome_text()
        self.assertIn("ᴄʀᴇᴀᴛᴇᴅ ʙʏ ᴘᴀʀꜱᴀ ᴀᴢɪᴍᴀ", welcome)
        self.assertNotIn("━━━━━━━━", welcome)
        for page in (1, 2, 3):
            self.assertIn(f"{page}/3", routes.help_page_text(page))

    def test_persian_rate_format_and_persisted_language(self):
        rendered = rates_text(ITEMS[:1], language="fa")
        self.assertIn("🇺🇸", rendered)
        self.assertIn("دلار آمریکا", rendered)
        self.assertIn("۴۲۰٬۰۰۰", rendered)
        self.assertIn("سازنده: پارسا عظیما", rendered)
        self.assertTrue(name_of(ITEMS[0], "en").startswith("🇺🇸"))
        self.assertTrue(name_of(ITEMS[0], "fa").startswith("\u200f🇺🇸"))
        with TemporaryDirectory() as directory:
            path = Path(directory) / "languages.sqlite3"
            with patch.object(localization, "DATABASE_PATH", path):
                self.assertEqual(localization.get_user_language(23, "fa-IR"), "fa")
                localization.set_user_language(23, "en")
                self.assertEqual(localization.get_user_language(23, "fa"), "en")
        self.assertIn("قیمت‌های لحظه‌ای", main_menu("fa").inline_keyboard[0][0].text)

    def test_persian_price_query_finds_multiple_assets(self):
        query = routes.normalize_query("قیمت دلار یا یورو")
        found = routes.find_assets(query, ITEMS)
        self.assertEqual([item["id"] for item in found], ["usd", "eur"])

    @patch.object(routes.api, "get_all", new_callable=AsyncMock)
    async def test_persian_conversion_uses_toman_price(self, get_all):
        get_all.return_value = {"items": ITEMS}
        message = FakeMessage("۱۰ دلار تبدیل کنه به تومان")

        await routes.keyword_query(message)

        self.assertIn("4,200,000", message.responses[0][0])

    @patch.object(routes.api, "get_all", new_callable=AsyncMock)
    async def test_ordinary_group_chat_is_ignored(self, get_all):
        message = FakeMessage("hello everyone")

        await routes.keyword_query(message)

        get_all.assert_not_awaited()
        self.assertEqual(message.responses, [])


if __name__ == "__main__":
    unittest.main()

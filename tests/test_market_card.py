import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

import market_card
from market_card import MarketCardRenderer, render_market_html


class MarketCardTests(unittest.TestCase):
    def test_persian_market_html_is_rtl_and_escapes_asset_content(self):
        html = render_market_html(
            [{
                "id": "usd",
                "name": {"fa": "<script>alert(1)</script>"},
                "price": 420000,
                "unit": "IRT",
                "change_pct": 1.2,
            }],
            language="fa",
            title="Market Image",
            timestamp=datetime(2024, 1, 2, tzinfo=timezone.utc),
        )

        self.assertIn('<html lang="fa" dir="rtl">', html)
        self.assertIn("۴۲۰٬۰۰۰", html)
        self.assertIn("تومان", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertIn("تصویر بازار", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("Market Image", html)
        self.assertIn("ساخته‌شده توسط پارسا عظیما", html)

    def test_empty_or_unsupported_market_data_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "without assets"):
            render_market_html([])
        with self.assertRaisesRegex(ValueError, "Unsupported language"):
            render_market_html([{"id": "usd", "price": 1}], language="fr")

    def test_english_market_card_explicitly_states_prices_are_in_toman(self):
        html = render_market_html(
            [{"id": "usd", "price": 420000, "unit": "IRT", "change_pct": 1.2}],
            language="en",
            title="Market Image",
        )

        self.assertIn('<html lang="en" dir="ltr">', html)
        self.assertIn("Prices are shown in Toman", html)


class MarketCardCacheTests(unittest.IsolatedAsyncioTestCase):
    async def test_prepared_images_are_reused_for_each_supported_language(self):
        renderer = MarketCardRenderer()
        usd = {"id": "usd", "price": 420000, "unit": "IRT", "change_pct": 1.2}
        gold = {"id": "gold-18k", "price": 3500000, "unit": "IRT", "change_pct": 0.4}
        with TemporaryDirectory() as directory:
            with patch.object(market_card, "IMAGE_CACHE_DIR", Path(directory)):
                with patch.object(renderer, "render", new_callable=AsyncMock, return_value=b"cached-png") as render:
                    await renderer.prepare({"items": [usd, gold]})

                    self.assertEqual(await renderer.get_image([usd], "en", "Currencies"), b"cached-png")
                    self.assertEqual(await renderer.get_image([usd], "fa", "Currencies"), b"cached-png")
                    self.assertEqual(render.await_count, 6)
                    self.assertEqual(len(list(Path(directory).glob("*.png"))), 6)

        await renderer.close()


if __name__ == "__main__":
    unittest.main()

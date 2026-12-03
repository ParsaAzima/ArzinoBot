import csv
import io
import json
import unittest

from exporters import format_rates_export


ITEMS = [
    {"id": "usd", "price": 420000, "unit": "IRT", "change_pct": 1.2},
    {
        "id": "custom",
        "name": {"en": "=1+1"},
        "price": 1,
        "unit": "USD",
        "change_pct": -0.5,
    },
]


class RatesExportTests(unittest.TestCase):
    def test_json_export_preserves_market_data_and_language(self):
        payload = json.loads(format_rates_export(ITEMS, "Market Rates", "en", "json"))

        self.assertEqual(payload["title"], "Market Rates")
        self.assertEqual(payload["language"], "en")
        self.assertEqual(payload["items"], ITEMS)
        self.assertIn("exported_at", payload)

    def test_markdown_export_escapes_table_delimiters(self):
        items = [{"id": "custom", "name": {"en": "Asset | one"}, "price": 12, "unit": "USD"}]

        result = format_rates_export(items, "Market Rates", "en", "md")

        self.assertIn("\\|", result)
        self.assertIn("| --- | --- | --- |", result)

    def test_csv_export_is_quoted_and_protects_formula_like_names(self):
        result = format_rates_export(ITEMS, "Market Rates", "en", "csv")
        rows = list(csv.DictReader(io.StringIO(result)))

        self.assertEqual(rows[0]["id"], "usd")
        self.assertEqual(rows[1]["name"], "'=1+1")
        self.assertEqual(rows[0]["price"], "420000")

    def test_unsupported_export_format_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported export format"):
            format_rates_export(ITEMS, "Market Rates", "en", "xml")


if __name__ == "__main__":
    unittest.main()

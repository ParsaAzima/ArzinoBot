import csv
from datetime import datetime, timezone
from io import StringIO
import json
import unicodedata

from formatters import change_text, name_of, price_text
from localization import translate

EXPORT_FORMATS = {
    "json": "json",
    "md": "md",
    "csv": "csv",
}

CSV_COLUMNS = (
    "id",
    "name",
    "price",
    "unit",
    "price_irt",
    "change_pct",
    "low_24h",
    "high_24h",
    "spread_pct",
    "sources",
)


def _markdown_cell(value: object) -> str:
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\r", "").replace("\n", "<br>")


def _safe_csv_text(value: object) -> str:
    text = str(value or "")
    candidate = text.lstrip()
    while candidate and unicodedata.category(candidate[0]) == "Cf":
        candidate = candidate[1:].lstrip()
    if candidate.startswith(("=", "+", "-", "@")):
        return f"'{text}"
    return text


def format_rates_export(
    items: list[dict],
    title: str,
    language: str,
    file_format: str,
) -> str:
    if language not in {"en", "fa"}:
        raise ValueError(f"Unsupported language: {language}")
    if file_format not in EXPORT_FORMATS:
        raise ValueError(f"Unsupported export format: {file_format}")

    if file_format == "json":
        return json.dumps(
            {
                "title": title,
                "language": language,
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "items": items,
            },
            ensure_ascii=False,
            indent=2,
        )

    if file_format == "md":
        rows = [
            f"# {_markdown_cell(translate(title, language))}",
            "",
            f"| {translate('Asset', language)} | {translate('Price', language)} | {translate('24h Change', language)} |",
            "| --- | --- | --- |",
        ]
        rows.extend(
            f"| {_markdown_cell(name_of(item, language))} "
            f"| {_markdown_cell(price_text(item, language))} "
            f"| {_markdown_cell(change_text(item.get('change_pct'), language))} |"
            for item in items
        )
        return "\n".join(rows) + "\n"

    output = StringIO(newline="")
    columns = [column for column in CSV_COLUMNS if column in {"id", "name", "price", "unit"} or any(column in item for item in items)]
    writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for item in items:
        row = dict(item)
        row["name"] = _safe_csv_text(name_of(item, language))
        row["id"] = _safe_csv_text(item.get("id", ""))
        row["unit"] = _safe_csv_text(item.get("unit", ""))
        writer.writerow(row)
    return output.getvalue()

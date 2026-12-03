from html import escape
from localization import translate


PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
RIGHT_TO_LEFT_MARK = "\u200f"

EN_NAMES = {
    "usd": "US Dollar", "usdt": "Tether", "eur": "Euro", "gbp": "British Pound",
    "aed": "UAE Dirham", "try": "Turkish Lira", "cny": "Chinese Yuan",
    "gold-18k": "18K Gold", "gold-24k": "24K Gold", "gold-mesghal": "Gold Mesghal",
    "coin-emami": "Emami Coin", "coin-bahar-azadi": "Bahar Azadi Coin",
    "coin-half": "Half Coin", "coin-quarter": "Quarter Coin", "coin-gram": "Gram Coin",
    "btc": "Bitcoin", "eth": "Ethereum", "sol": "Solana", "xrp": "XRP",
    "bnb": "BNB", "doge": "Dogecoin", "ton": "Toncoin", "brent": "Brent Oil",
    "wti": "WTI Oil", "xau": "Gold", "xag": "Silver", "chf": "Swiss Franc",
    "jpy": "Japanese Yen", "cad": "Canadian Dollar", "aud": "Australian Dollar",
    "rub": "Russian Ruble", "afn": "Afghan Afghani", "azn": "Azerbaijani Manat",
}

CURRENCY_FLAGS = {
    "usd": "🇺🇸",
    "eur": "🇪🇺",
    "gbp": "🇬🇧",
    "aed": "🇦🇪",
    "try": "🇹🇷",
    "cny": "🇨🇳",
    "chf": "🇨🇭",
    "jpy": "🇯🇵",
    "cad": "🇨🇦",
    "aud": "🇦🇺",
    "rub": "🇷🇺",
    "afn": "🇦🇫",
    "azn": "🇦🇿",
    "inr": "🇮🇳",
    "pkr": "🇵🇰",
    "amd": "🇦🇲",
}


def fa_number(value, language: str = "en") -> str:
    if value is None:
        return "—"
    try:
        result = f"{float(value):,.2f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        result = str(value)
    if language == "fa":
        return result.translate(PERSIAN_DIGITS).replace(",", "٬").replace(".", "٫")
    return result


def name_of(item: dict, language: str = "en") -> str:
    item_id = item.get("id", "Unknown")
    flag = CURRENCY_FLAGS.get(item_id)
    if language == "fa":
        name = (
            (item.get("name") or {}).get("fa")
            or translate(EN_NAMES.get(item_id) or (item.get("name") or {}).get("en") or item_id, "fa")
        )
        if flag:
            return f"{RIGHT_TO_LEFT_MARK}{flag} {name.removeprefix(RIGHT_TO_LEFT_MARK)}"
        return name if name.startswith(RIGHT_TO_LEFT_MARK) else f"{RIGHT_TO_LEFT_MARK}{name}"
    name = EN_NAMES.get(item_id) or (item.get("name") or {}).get("en") or item_id
    localized_name = translate(str(name), language)
    return f"{flag} {localized_name}" if flag else localized_name


def price_text(item: dict, language: str = "en") -> str:
    price = fa_number(item.get("price"), language)
    unit = str(item.get("unit", "USD")).upper()
    suffix = translate("Toman", language) if unit == "IRT" else (
        f"\u2066{unit}\u2069" if language == "fa" else translate(unit, language)
    )
    result = f"{price} {suffix}"
    if item.get("price_irt") is not None and unit != "IRT":
        result += f"  ·  {fa_number(item['price_irt'], language)} {translate('Toman', language)}"
    return result


def change_text(value, language: str = "en") -> str:
    if value is None:
        return translate("N/A", language)
    try:
        change = float(value)
    except (TypeError, ValueError):
        return translate("N/A", language)
    sign = "+" if change > 0 else ""
    return f"{sign}{fa_number(change, language)}%"


def rates_text(items: list[dict], title: str = "Market Rates", language: str = "en") -> str:
    lines = [f"<b>ᴀʀᴢɪɴᴏ  ·  {escape(translate(title, language))}</b>"]
    for item in items:
        lines.append(
            f"<b>{escape(name_of(item, language))}</b>\n"
            f"{escape(price_text(item, language))}  ·  {translate('24H', language)} "
            f"{escape(change_text(item.get('change_pct'), language))}"
        )
    lines.append(f"<i>{translate('Created by Parsa Azima', language)}</i>")
    return ("\u200f" if language == "fa" else "") + "\n\n".join(lines)


def detail_text(item: dict, language: str = "en") -> str:
    lines = [
        f"<b>ᴀʀᴢɪɴᴏ  ·  {escape(name_of(item, language))}</b>",
        f"<b>{translate('Price', language)}:</b> {escape(price_text(item, language))}",
        f"<b>{translate('24h Change', language)}:</b> {escape(change_text(item.get('change_pct'), language))}",
    ]
    unit = translate("Toman", language) if item.get("unit") == "IRT" else (
        f"\u2066{escape(str(item.get('unit', '')))}\u2069" if language == "fa"
        else translate(str(item.get("unit", "")), language)
    )
    for key, label in (("low_24h", "24h Low"), ("high_24h", "24h High")):
        if item.get(key) is not None:
            lines.append(f"<b>{translate(label, language)}:</b> {fa_number(item[key], language)} {escape(unit)}")
    if item.get("spread_pct") is not None:
        lines.append(f"<b>{translate('Source Spread', language)}:</b> {fa_number(item['spread_pct'], language)}%")
    if item.get("sources") is not None:
        lines.append(f"<b>{translate('Sources', language)}:</b> {fa_number(item['sources'], language)}")
    lines.append(f"<i>{translate('Created by Parsa Azima', language)}</i>")
    return ("\u200f" if language == "fa" else "") + "\n".join(lines)

import asyncio
import base64
from datetime import datetime, timedelta, timezone
from html import escape
import hashlib
import json
from pathlib import Path
from string import Template

from playwright.async_api import Browser, Playwright, async_playwright

from formatters import change_text, name_of, price_text
from localization import translate

PROJECT_DIR = Path(__file__).resolve().parent
FONT_DIR = PROJECT_DIR / "dana" / "woff2"
IMAGE_CACHE_DIR = PROJECT_DIR / "market_images"

PAGE_TEMPLATE = Template("""<!doctype html>
<html lang="$LANGUAGE" dir="$DIRECTION">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    $FONT_FACE
    * { box-sizing: border-box; }
    html { background: #fff; }
    body {
      margin: 0;
      color: #171717;
      background: #fff;
      font-family: Dana, Tahoma, Arial, sans-serif;
      -webkit-font-smoothing: antialiased;
    }
    body.dark { color: #f0f1f3; background: #111315; }
    .page { width: 1000px; padding: 42px 44px 30px; margin: 0 auto; }
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding-bottom: 22px;
      border-bottom: 1px solid #ededed;
    }
    .brand {
      direction: ltr;
      font-size: 15px;
      font-weight: 700;
      letter-spacing: 2.4px;
    }
    .brand span { color: #858585; font-weight: 400; letter-spacing: 1.2px; }
    .live {
      display: flex;
      align-items: center;
      gap: 8px;
      color: #666;
      font-size: 12px;
      font-weight: 500;
    }
    .live-mark { width: 7px; height: 7px; border-radius: 50%; background: #242424; }
    .intro { padding: 30px 0 22px; }
    .eyebrow {
      margin: 0 0 8px;
      color: #737373;
      font-size: 12px;
      font-weight: 500;
      letter-spacing: .5px;
    }
    h1 { margin: 0; font-size: 34px; line-height: 1.45; font-weight: 700; }
    .subtitle { margin: 6px 0 0; color: #737373; font-size: 14px; line-height: 1.8; }
    .meta {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 13px 0;
      margin-bottom: 14px;
      border-top: 1px solid #ededed;
      color: #737373;
      font-size: 12px;
    }
    .timestamp { direction: ltr; unicode-bidi: isolate; font-variant-numeric: tabular-nums; }
    .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
    .card {
      min-height: 156px;
      padding: 20px 21px 17px;
      border: 1px solid #e9e9e9;
      border-radius: 15px;
      background: #fff;
    }
    .card-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
    .asset-name { display: flex; min-width: 0; align-items: center; gap: 9px; color: #222; font-size: 16px; font-weight: 600; }
    .asset-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .asset-marks { display: inline-flex; flex: 0 0 auto; align-items: center; gap: 5px; }
    .asset-icon { display: block; width: 25px; height: 25px; }
    .flag { display: block; width: 27px; height: 19px; overflow: hidden; border: 1px solid #e8e8e8; border-radius: 4px; }
    .flag svg { display: block; width: 100%; height: 100%; }
    .asset-id {
      flex: 0 0 auto;
      padding: 4px 7px;
      border-radius: 6px;
      background: #f5f5f5;
      color: #666;
      direction: ltr;
      font-family: Arial, sans-serif;
      font-size: 10px;
      letter-spacing: .35px;
    }
    .price {
      margin-top: 16px;
      color: #111;
      direction: $DIRECTION;
      font-size: 26px;
      font-weight: 700;
      line-height: 1.45;
      overflow-wrap: anywhere;
      unicode-bidi: plaintext;
      font-variant-numeric: tabular-nums;
    }
    .change-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding-top: 10px;
      margin-top: 9px;
      border-top: 1px solid #f0f0f0;
      color: #777;
      font-size: 13px;
    }
    .change { color: #333; direction: ltr; unicode-bidi: isolate; font-variant-numeric: tabular-nums; }
    footer {
      display: flex;
      justify-content: space-between;
      padding-top: 20px;
      margin-top: 16px;
      border-top: 1px solid #ededed;
      color: #858585;
      font-size: 11px;
    }
    footer .brand-foot { direction: ltr; letter-spacing: .7px; }
    body.dark .topbar, body.dark .meta, body.dark footer { border-color: #30343a; }
    body.dark .brand span, body.dark .live, body.dark .eyebrow, body.dark .subtitle,
    body.dark .meta, body.dark .change-row, body.dark footer { color: #a4aab3; }
    body.dark .live-mark { background: #e6e8eb; }
    body.dark .card { background: #191c20; border-color: #30343a; }
    body.dark .asset-name, body.dark .price, body.dark .change { color: #f2f3f5; }
    body.dark .asset-id { background: #292d33; color: #c1c6ce; }
    body.dark .change-row { border-color: #30343a; }
    body.dark .flag { border-color: #41464e; }
  </style>
</head>
<body class="$THEME">
  <main class="page" id="market-card">
    <header class="topbar">
      <div class="brand">ARZINO <span>MARKETS</span></div>
      <div class="live"><span class="live-mark"></span><span>$LIVE_LABEL</span></div>
    </header>
    <section class="intro">
      <p class="eyebrow">$EYEBROW</p>
      <h1>$TITLE</h1>
      <p class="subtitle">$SUBTITLE</p>
    </section>
    <div class="meta">
      <span>$COUNT_LABEL</span>
      <time class="timestamp">$TIMESTAMP</time>
    </div>
    <section class="grid">$CARDS</section>
    <footer>
      <span>$CREATOR</span>
      <span class="brand-foot">ARZINO&nbsp;&nbsp;·&nbsp;&nbsp;MARKET DATA</span>
    </footer>
  </main>
</body>
</html>""")


def _font_face_css() -> str:
    faces = []
    for weight, filename in ((400, "dana-regular.woff2"), (500, "dana-medium.woff2"), (700, "dana-bold.woff2")):
        font_path = FONT_DIR / filename
        if font_path.is_file():
            encoded = base64.b64encode(font_path.read_bytes()).decode("ascii")
            faces.append(
                f"@font-face {{ font-family: Dana; font-style: normal; font-weight: {weight}; "
                f"src: url(data:font/woff2;base64,{encoded}) format('woff2'); }}"
            )
    return "\n".join(faces)


FLAG_COUNTRIES = {
    "usd": "us", "eur": "eu", "gbp": "gb", "aed": "ae", "try": "tr",
    "cny": "cn", "cad": "ca", "aud": "au", "chf": "ch", "jpy": "jp",
    "rub": "ru", "inr": "in", "pkr": "pk", "afn": "af", "azn": "az",
    "amd": "am", "qar": "qa", "sar": "sa", "kwd": "kw", "bhd": "bh",
    "omr": "om", "iqd": "iq", "nzd": "nz", "dkk": "dk", "sek": "se",
    "nok": "no", "myr": "my", "sgd": "sg", "lkr": "lk", "thb": "th",
}

CURRENCY_SYMBOLS = {
    "usd": "$", "eur": "€", "gbp": "£", "aed": "د.إ", "try": "₺",
    "cny": "¥", "cad": "C$", "aud": "A$", "chf": "Fr", "jpy": "¥",
    "rub": "₽", "inr": "₹", "pkr": "₨", "afn": "؋", "azn": "₼", "amd": "֏",
    "qar": "ر.ق", "sar": "﷼", "kwd": "د.ك", "bhd": "د.ب", "omr": "ر.ع.",
    "iqd": "ع.د", "nzd": "NZ$", "dkk": "kr", "sek": "kr", "nok": "kr",
    "myr": "RM", "sgd": "S$", "lkr": "Rs", "thb": "฿",
}

FLAG_SVGS = {
    "us": '<rect width="28" height="20" fill="#fff"/><path fill="#c43b45" d="M0 0h28v2H0zm0 4h28v2H0zm0 4h28v2H0zm0 4h28v2H0zm0 4h28v2H0z"/><path fill="#23406b" d="M0 0h12v10H0z"/>',
    "eu": '<rect width="28" height="20" fill="#24458c"/><g fill="#f3cf55"><circle cx="14" cy="3" r="1"/><circle cx="18" cy="4" r="1"/><circle cx="21" cy="7" r="1"/><circle cx="22" cy="10" r="1"/><circle cx="21" cy="13" r="1"/><circle cx="18" cy="16" r="1"/><circle cx="14" cy="17" r="1"/><circle cx="10" cy="16" r="1"/><circle cx="7" cy="13" r="1"/><circle cx="6" cy="10" r="1"/><circle cx="7" cy="7" r="1"/><circle cx="10" cy="4" r="1"/></g>',
    "gb": '<rect width="28" height="20" fill="#24416f"/><path d="M0 0l28 20M28 0L0 20" stroke="#fff" stroke-width="5"/><path d="M0 0l28 20M28 0L0 20" stroke="#c83b45" stroke-width="2"/><path d="M14 0v20M0 10h28" stroke="#fff" stroke-width="7"/><path d="M14 0v20M0 10h28" stroke="#c83b45" stroke-width="3"/>',
    "ae": '<rect width="28" height="7" fill="#33935d"/><rect y="7" width="28" height="6" fill="#fff"/><rect y="13" width="28" height="7" fill="#282828"/><rect width="7" height="20" fill="#c83b45"/>',
    "tr": '<rect width="28" height="20" fill="#c83b45"/><circle cx="11" cy="10" r="6" fill="#fff"/><circle cx="13" cy="10" r="4.8" fill="#c83b45"/><path fill="#fff" d="M18 6l1.2 2.7 2.9.2-2.2 1.8.7 2.8-2.6-1.5-2.5 1.5.7-2.8-2.2-1.8 2.8-.2z"/>',
    "cn": '<rect width="28" height="20" fill="#c83b45"/><path fill="#f3d45b" d="M6 3l1 2.4 2.5.2-1.9 1.5.6 2.4-2.2-1.3-2.2 1.3.6-2.4-1.9-1.5 2.5-.2z"/>',
    "ca": '<rect width="28" height="20" fill="#fff"/><path fill="#c83b45" d="M0 0h7v20H0zm21 0h7v20h-7zM14 3l1.2 3 2-.8-.8 2.4 2.2 1-3 1.4 1 4h-5.2l1-4-3-1.4 2.2-1-.8-2.4 2 .8z"/>',
    "au": '<rect width="28" height="20" fill="#24416f"/><path d="M0 0l12 9M12 0L0 9" stroke="#fff" stroke-width="3"/><path d="M0 0l12 9M12 0L0 9" stroke="#c83b45" stroke-width="1"/><path d="M6 0v9M0 4.5h12" stroke="#fff" stroke-width="3"/><path d="M6 0v9M0 4.5h12" stroke="#c83b45" stroke-width="1"/><g fill="#fff"><circle cx="20" cy="5" r="1"/><circle cx="23" cy="11" r="1"/><circle cx="17" cy="15" r="1"/><circle cx="24" cy="17" r="1"/></g>',
    "ch": '<rect width="28" height="20" fill="#c83b45"/><path fill="#fff" d="M12 4h4v4h4v4h-4v4h-4v-4H8V8h4z"/>',
    "jp": '<rect width="28" height="20" fill="#fff"/><circle cx="14" cy="10" r="6" fill="#bc3444"/>',
    "ru": '<rect width="28" height="7" fill="#fff"/><rect y="7" width="28" height="6" fill="#31558b"/><rect y="13" width="28" height="7" fill="#c83b45"/>',
    "in": '<rect width="28" height="7" fill="#ed963d"/><rect y="7" width="28" height="6" fill="#fff"/><rect y="13" width="28" height="7" fill="#32845a"/><circle cx="14" cy="10" r="2.5" fill="none" stroke="#31518a" stroke-width=".8"/>',
    "pk": '<rect width="28" height="20" fill="#176b4a"/><rect width="6" height="20" fill="#fff"/><circle cx="16" cy="10" r="5" fill="#fff"/><circle cx="18" cy="9" r="4.2" fill="#176b4a"/>',
    "af": '<rect width="9.4" height="20" fill="#222"/><rect x="9.3" width="9.4" height="20" fill="#c83b45"/><rect x="18.6" width="9.4" height="20" fill="#32845a"/><path d="M12 6h4v8h-4z" fill="none" stroke="#fff" stroke-width=".8"/>',
    "az": '<rect width="28" height="7" fill="#38a7d2"/><rect y="7" width="28" height="6" fill="#c83b45"/><rect y="13" width="28" height="7" fill="#3b8c5a"/><circle cx="13" cy="10" r="2.5" fill="#fff"/><circle cx="14" cy="10" r="2" fill="#c83b45"/>',
    "am": '<rect width="28" height="7" fill="#c83b45"/><rect y="7" width="28" height="6" fill="#31558b"/><rect y="13" width="28" height="7" fill="#e58a3d"/>',
    "qa": '<rect width="28" height="20" fill="#741f3c"/><path fill="#fff" d="M0 0h8l2 2-2 2 2 2-2 2 2 2-2 2 2 2-2 2 2 2-2 2H0z"/>',
    "sa": '<rect width="28" height="20" fill="#176b4a"/><path d="M6 13h16M8 11l2 2-2 2" stroke="#fff" stroke-width="1.2"/>',
    "kw": '<rect width="28" height="7" fill="#32845a"/><rect y="7" width="28" height="6" fill="#fff"/><rect y="13" width="28" height="7" fill="#c83b45"/><path fill="#222" d="M0 0h7v20H0l4-5V5z"/>',
    "bh": '<rect width="28" height="20" fill="#c83b45"/><path fill="#fff" d="M0 0h9l-2 2 2 2-2 2 2 2-2 2 2 2-2 2 2 2-2 2H0z"/>',
    "om": '<rect width="28" height="7" fill="#fff"/><rect y="7" width="28" height="6" fill="#c83b45"/><rect y="13" width="28" height="7" fill="#32845a"/><rect width="7" height="20" fill="#c83b45"/>',
    "iq": '<rect width="28" height="7" fill="#c83b45"/><rect y="7" width="28" height="6" fill="#fff"/><rect y="13" width="28" height="7" fill="#222"/>',
    "nz": '<rect width="28" height="20" fill="#24416f"/><g fill="#c83b45" stroke="#fff" stroke-width=".6"><path d="M20 3l1 2 2-.4-1.3 1.5 1 1.8-2-.8-1.4 1.3.2-2-1.8-1 2-.4z"/><path d="M24 12l.7 1.5 1.6-.2-1 1.1.7 1.4-1.5-.6-1 .9.2-1.5-1.3-.8 1.5-.3z"/></g>',
    "dk": '<rect width="28" height="20" fill="#c83b45"/><path d="M8 0v20M0 10h28" stroke="#fff" stroke-width="3"/>',
    "se": '<rect width="28" height="20" fill="#28639a"/><path d="M8 0v20M0 10h28" stroke="#f2cf54" stroke-width="3"/>',
    "no": '<rect width="28" height="20" fill="#c83b45"/><path d="M8 0v20M0 10h28" stroke="#fff" stroke-width="5"/><path d="M8 0v20M0 10h28" stroke="#24416f" stroke-width="2.5"/>',
    "my": '<rect width="28" height="20" fill="#fff"/><path fill="#c83b45" d="M0 0h28v2H0zm0 4h28v2H0zm0 4h28v2H0zm0 4h28v2H0zm0 4h28v2H0z"/><path fill="#24416f" d="M0 0h12v10H0z"/><circle cx="5" cy="5" r="3" fill="#f3cf55"/><circle cx="6" cy="5" r="2.4" fill="#24416f"/>',
    "sg": '<rect width="28" height="10" fill="#c83b45"/><rect y="10" width="28" height="10" fill="#fff"/><circle cx="7" cy="5" r="3" fill="#fff"/><circle cx="8" cy="5" r="2.4" fill="#c83b45"/>',
    "lk": '<rect width="28" height="20" fill="#e8a741"/><rect x="2" y="2" width="24" height="16" fill="#7b302f"/><rect x="3" y="3" width="2" height="14" fill="#32845a"/>',
    "th": '<rect width="28" height="20" fill="#c83b45"/><rect y="4" width="28" height="12" fill="#fff"/><rect y="7" width="28" height="6" fill="#24416f"/>',
}


def _flag_markup(item_id: str) -> str:
    country = FLAG_COUNTRIES.get(item_id)
    if country is None:
        return ""
    svg = FLAG_SVGS.get(country, '<rect width="28" height="20" fill="#68758a"/><text x="14" y="14" text-anchor="middle" fill="#fff" font-size="8">?</text>')
    return f'<span class="flag"><svg viewBox="0 0 28 20" aria-hidden="true">{svg}</svg></span>'


def _asset_icon_markup(item_id: str) -> str:
    if item_id in CURRENCY_SYMBOLS:
        symbol = escape(CURRENCY_SYMBOLS[item_id])
        return f'<svg class="asset-icon" viewBox="0 0 28 28" aria-hidden="true"><circle cx="14" cy="14" r="12" fill="#eef1f4"/><text x="14" y="19" text-anchor="middle" fill="#45505e" font-size="13" font-weight="700">{symbol}</text></svg>'
    if "gold" in item_id or item_id in {"xau", "xpt", "xpd"}:
        return '<svg class="asset-icon" viewBox="0 0 28 28" aria-hidden="true"><path d="M4 19l3-10h14l3 10-4 4H8z" fill="#d7ae53" stroke="#a57c2c" stroke-width="1.2"/><path d="M7 9l4 4h6l4-4M7 19h14" fill="none" stroke="#f8e3a8" stroke-width="1.2"/></svg>'
    if "coin" in item_id or item_id in {"silver-999", "xag"}:
        fill = "#bdc5cc" if item_id in {"silver-999", "xag"} else "#d7ae53"
        return f'<svg class="asset-icon" viewBox="0 0 28 28" aria-hidden="true"><circle cx="14" cy="14" r="11" fill="{fill}" stroke="#8a7448" stroke-width="1.2"/><circle cx="14" cy="14" r="7" fill="none" stroke="#fff4d0" stroke-width="1.2"/><path d="M14 8v12M10 11h6M10 17h6" stroke="#fff4d0" stroke-width="1.2"/></svg>'
    if item_id in {"btc", "eth", "usdt", "sol", "xrp", "dot", "bnb", "doge", "ltc", "trx", "ada", "ton", "bch", "paxg"}:
        symbol = {"btc": "₿", "eth": "Ξ", "usdt": "₮"}.get(item_id, "◆")
        symbol = escape(symbol)
        return f'<svg class="asset-icon" viewBox="0 0 28 28" aria-hidden="true"><circle cx="14" cy="14" r="12" fill="#e8edf2"/><text x="14" y="19" text-anchor="middle" fill="#394554" font-size="14" font-weight="700">{symbol}</text></svg>'
    if "oil" in item_id or "brent" in item_id or "wti" in item_id or "gas" in item_id:
        return '<svg class="asset-icon" viewBox="0 0 28 28" aria-hidden="true"><path d="M14 3C11 9 6 13 6 18a8 8 0 0016 0c0-5-5-9-8-15z" fill="#596575"/><path d="M15 10l-4 7h3l-1 5 5-8h-3z" fill="#fff"/></svg>'
    return '<svg class="asset-icon" viewBox="0 0 28 28" aria-hidden="true"><path d="M14 2l11 12-11 12L3 14z" fill="#778392"/><circle cx="14" cy="14" r="4" fill="#fff"/></svg>'


def _asset_card(item: dict, language: str) -> str:
    raw_item_id = str(item.get("id", ""))
    item_id = raw_item_id
    label = name_of(item, language)
    if language == "fa":
        item_id = f"\u2066{item_id}\u2069"
    direction = "rtl" if language == "fa" else "ltr"
    return (
        f'<article class="card" dir="{direction}">'
        '<div class="card-head">'
        f'<div class="asset-name"><span class="asset-label">{escape(label)}</span>'
        f'<span class="asset-marks">{_asset_icon_markup(raw_item_id)}{_flag_markup(raw_item_id)}</span></div>'
        f'<div class="asset-id">{escape(item_id.upper())}</div>'
        "</div>"
        f'<div class="price">{escape(price_text(item, language))}</div>'
        '<div class="change-row">'
        f'<span>{translate("24h Change", language)}</span>'
        f'<span class="change">{escape(change_text(item.get("change_pct"), language))}</span>'
        "</div>"
        "</article>"
    )


def render_market_html(
    items: list[dict],
    language: str = "fa",
    title: str | None = None,
    timestamp: datetime | None = None,
    theme: str = "light",
) -> str:
    if language not in {"fa", "en"}:
        raise ValueError(f"Unsupported language: {language}")
    if theme not in {"light", "dark"}:
        raise ValueError(f"Unsupported image theme: {theme}")
    if not items:
        raise ValueError("Cannot render a market card without assets.")

    labels = {
        "fa": {
            "live": "بازار",
            "eyebrow": "گزارش بازار",
            "title": "نمای بازار",
            "subtitle": "قیمت‌ها به تومان هستند",
            "count": f"{len(items)} دارایی",
            "creator": "ساخته‌شده توسط پارسا عظیما",
        },
        "en": {
            "live": "LIVE MARKET",
            "eyebrow": "MARKET SNAPSHOT",
            "title": "Market overview",
            "subtitle": "Prices are shown in Toman",
            "count": f"{len(items)} assets",
            "creator": "Created by Parsa Azima",
        },
    }[language]
    timestamp = timestamp or datetime.now(timezone.utc).astimezone(
        timezone(timedelta(hours=3, minutes=30))
    )
    formatted_time = timestamp.strftime("%Y/%m/%d  ·  %H:%M")
    if language == "fa":
        formatted_time = formatted_time.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
    direction = "rtl" if language == "fa" else "ltr"
    cards = "\n".join(_asset_card(item, language) for item in items)
    return PAGE_TEMPLATE.substitute(
        LANGUAGE=language,
        DIRECTION=direction,
        THEME=theme,
        FONT_FACE=_font_face_css(),
        LIVE_LABEL=escape(labels["live"]),
        EYEBROW=escape(labels["eyebrow"]),
        TITLE=escape(translate(title or labels["title"], language)),
        SUBTITLE=escape(labels["subtitle"]),
        COUNT_LABEL=escape(labels["count"]),
        TIMESTAMP=escape(formatted_time),
        CARDS=cards,
        CREATOR=escape(labels["creator"]),
    )


class MarketCardRenderer:
    def __init__(self, executable_path: str | None = None) -> None:
        self._executable_path = executable_path
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._lock = asyncio.Lock()
        self._image_cache: dict[tuple[str, str, str, str], bytes] = {}

    @staticmethod
    def _cache_key(items: list[dict], language: str, title: str, theme: str) -> tuple[str, str, str, str]:
        payload = json.dumps(items, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
        return language, title, theme, hashlib.sha256(payload).hexdigest()

    async def get_image(
        self,
        items: list[dict],
        language: str,
        title: str,
        theme: str = "light",
    ) -> bytes:
        key = self._cache_key(items, language, title, theme)
        cached_image = self._image_cache.get(key)
        if cached_image is not None:
            return cached_image
        image = await self.render(items, language, title, theme)
        self._image_cache[key] = image
        return image

    async def prepare(self, data: dict) -> None:
        from ui import CATEGORIES, CATEGORY_IDS

        source_items = data.get("items", [])
        snapshots = {
            "all": (
                [item for item in source_items if item.get("price") is not None and item.get("unit") == "IRT"][:30],
                "Market Image",
            ),
        }
        for scope, item_ids in CATEGORY_IDS.items():
            wanted = set(item_ids)
            snapshots[scope] = (
                [item for item in source_items if item.get("id") in wanted and item.get("price") is not None],
                CATEGORIES[scope],
            )

        semaphore = asyncio.Semaphore(3)

        async def render_snapshot(
            language: str,
            items: list[dict],
            title: str,
            theme: str,
        ) -> tuple[tuple[str, str, str, str], bytes]:
            key = self._cache_key(items, language, title, theme)
            async with semaphore:
                return key, await self.render(items, language, title, theme)

        jobs = [
            render_snapshot(language, items, title, theme)
            for language in ("en", "fa")
            for theme in ("light", "dark")
            for items, title in snapshots.values()
            if items
        ]
        rendered = await asyncio.gather(*jobs)
        self._image_cache = {key: image for key, image in rendered}
        IMAGE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        for language in ("en", "fa"):
            for theme in ("light", "dark"):
                for scope, (items, title) in snapshots.items():
                    (IMAGE_CACHE_DIR / f"{language}_{scope}.png").unlink(missing_ok=True)
                    image_path = IMAGE_CACHE_DIR / f"{language}_{theme}_{scope}.png"
                    if not items:
                        image_path.unlink(missing_ok=True)
                        continue
                    image = self._image_cache.get(self._cache_key(items, language, title, theme))
                    if image is not None:
                        image_path.write_bytes(image)

    async def _get_browser(self) -> Browser:
        async with self._lock:
            if self._browser is None:
                self._playwright = await async_playwright().start()
                try:
                    self._browser = await self._playwright.chromium.launch(
                        headless=True,
                        executable_path=self._executable_path,
                    )
                except Exception:
                    await self._playwright.stop()
                    self._playwright = None
                    raise
            return self._browser

    async def render(
        self,
        items: list[dict],
        language: str = "fa",
        title: str | None = None,
        theme: str = "light",
    ) -> bytes:
        html = render_market_html(items, language, title, theme=theme)
        browser = await self._get_browser()
        page = await browser.new_page(
            viewport={"width": 1000, "height": 1200},
            device_scale_factor=1,
        )
        try:
            await page.set_content(html, wait_until="load")
            await page.evaluate("document.fonts.ready")
            return await page.locator("#market-card").screenshot(
                type="png",
                animations="disabled",
            )
        finally:
            await page.close()

    async def close(self) -> None:
        async with self._lock:
            if self._browser is not None:
                await self._browser.close()
                self._browser = None
            if self._playwright is not None:
                await self._playwright.stop()
                self._playwright = None
            self._image_cache.clear()


market_card_renderer = MarketCardRenderer()

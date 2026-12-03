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
    .asset-name { overflow: hidden; color: #222; font-size: 16px; font-weight: 600; text-overflow: ellipsis; white-space: nowrap; }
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
  </style>
</head>
<body>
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


def _asset_card(item: dict, language: str) -> str:
    item_id = str(item.get("id", ""))
    label = name_of(item, language)
    if language == "fa":
        item_id = f"\u2066{item_id}\u2069"
    direction = "rtl" if language == "fa" else "ltr"
    return (
        f'<article class="card" dir="{direction}">'
        '<div class="card-head">'
        f'<div class="asset-name">{escape(label)}</div>'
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
) -> str:
    if language not in {"fa", "en"}:
        raise ValueError(f"Unsupported language: {language}")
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
        self._image_cache: dict[tuple[str, str, str], bytes] = {}

    @staticmethod
    def _cache_key(items: list[dict], language: str, title: str) -> tuple[str, str, str]:
        payload = json.dumps(items, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
        return language, title, hashlib.sha256(payload).hexdigest()

    async def get_image(
        self,
        items: list[dict],
        language: str,
        title: str,
    ) -> bytes:
        key = self._cache_key(items, language, title)
        cached_image = self._image_cache.get(key)
        if cached_image is not None:
            return cached_image
        image = await self.render(items, language, title)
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

        async def render_snapshot(language: str, items: list[dict], title: str) -> tuple[tuple[str, str, str], bytes]:
            key = self._cache_key(items, language, title)
            async with semaphore:
                return key, await self.render(items, language, title)

        jobs = [
            render_snapshot(language, items, title)
            for language in ("en", "fa")
            for items, title in snapshots.values()
            if items
        ]
        rendered = await asyncio.gather(*jobs)
        self._image_cache = {key: image for key, image in rendered}
        IMAGE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        for language in ("en", "fa"):
            for scope, (items, title) in snapshots.items():
                image_path = IMAGE_CACHE_DIR / f"{language}_{scope}.png"
                if not items:
                    image_path.unlink(missing_ok=True)
                    continue
                image = self._image_cache.get(self._cache_key(items, language, title))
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

    async def render(self, items: list[dict], language: str = "fa", title: str | None = None) -> bytes:
        html = render_market_html(items, language, title)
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

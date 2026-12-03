from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from localization import translate

CATEGORIES = {
    "currency": "Currencies",
    "gold": "Gold & Metals",
    "coin": "Coins",
    "crypto": "Crypto",
    "oil": "Oil & Energy",
}

CATEGORY_IDS = {
    "currency": ["usd", "eur", "gbp", "aed", "try", "cny", "cad", "aud", "chf", "jpy", "rub", "inr", "pkr", "afn", "azn", "amd"],
    "gold": ["gold-18k", "gold-24k", "gold-mesghal", "xau", "xag", "xpt", "xpd", "silver-999"],
    "coin": ["coin-emami", "coin-bahar-azadi", "coin-half", "coin-quarter", "coin-gram"],
    "crypto": ["usdt", "btc", "eth", "sol", "xrp", "dot", "bnb", "doge", "ltc", "trx", "ada", "ton", "bch", "paxg"],
    "oil": ["brent", "brent-spot", "wti", "wti-spot", "opec-basket", "natural-gas"],
}



def main_menu(language: str = "en", compact: bool = False) -> InlineKeyboardMarkup:
    if compact:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=translate("Live Rates", language), callback_data="rates:all", style="success")],
            [InlineKeyboardButton(text=translate("Market Image", language), callback_data="view:all:image:home", style="primary")],
        ])

    return InlineKeyboardMarkup(inline_keyboard=[
        # Main actions
        [
            InlineKeyboardButton(text=translate("Live Rates", language), callback_data="rates:all", style="success"),
        ],
        [
            InlineKeyboardButton(text=translate("Market Image", language), callback_data="view:all:image:home", style="primary"),
        ],

        # Market categories
        [
            InlineKeyboardButton(text=translate("Currencies", language), callback_data="cat:currency", style="primary"),
            InlineKeyboardButton(text=translate("Gold & Metals", language), callback_data="cat:gold", style="success"),
        ],
        [
            InlineKeyboardButton(text=translate("Coins", language), callback_data="cat:coin", style="danger"),
            InlineKeyboardButton(text=translate("Crypto", language), callback_data="cat:crypto", style="primary"),
        ],
        [
            InlineKeyboardButton(text=translate("Oil & Energy", language), callback_data="cat:oil", style="success"),
            InlineKeyboardButton(text=translate("Search", language), callback_data="search", style="danger"),
        ],

        # Tools
        [
            InlineKeyboardButton(text=translate("Convert", language), callback_data="convert", style="primary"),
            InlineKeyboardButton(text=translate("Help", language), callback_data="help", style="success"),
        ],
        [
            InlineKeyboardButton(text=translate("Refresh Rates", language), callback_data="rates:refresh", style="success"),
        ],

        # Preferences
        [
            InlineKeyboardButton(text=translate("Language", language), callback_data="language", style="primary"),
            InlineKeyboardButton(text=translate("Settings", language), callback_data="settings", style="danger"),
        ],

        # Repository
        [
            InlineKeyboardButton(
                text="GitHub",
                url="https://github.com/ParsaAzima/ArzinoBot",
                style="primary",
            ),
        ],
    ])

def export_buttons(scope: str, language: str = "en") -> list[InlineKeyboardButton]:
    return [
        InlineKeyboardButton(text=translate("Export JSON", language), callback_data=f"export:json:{scope}", style="primary"),
        InlineKeyboardButton(text=translate("Export Markdown", language), callback_data=f"export:md:{scope}", style="primary"),
        InlineKeyboardButton(text=translate("Export CSV", language), callback_data=f"export:csv:{scope}", style="primary"),
    ]

def back_menu(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=translate("Back", language), callback_data="home", style="primary")]
    ])

def _view_buttons(scope: str, language: str, source_message: str | None = None) -> list[InlineKeyboardButton]:
    suffix = f":{source_message}" if source_message else ""
    return [
        InlineKeyboardButton(text=translate("Text Only", language), callback_data=f"view:{scope}:text{suffix}", style="primary"),
        InlineKeyboardButton(text=translate("Image Only", language), callback_data=f"view:{scope}:image{suffix}", style="primary"),
        InlineKeyboardButton(text=translate("Image + Text", language), callback_data=f"view:{scope}:both{suffix}", style="success"),
    ]

def rates_keyboard(language: str = "en", image_scope: str = "all", compact: bool = False) -> InlineKeyboardMarkup:
    rows = [_view_buttons(image_scope, language)]
    if not compact:
        rows.extend([
            export_buttons(image_scope, language),
            [InlineKeyboardButton(text=translate("Back", language), callback_data="home", style="primary")],
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def image_mode_keyboard(
    scope: str,
    source_message: str,
    language: str = "en",
    compact: bool = False,
) -> InlineKeyboardMarkup:
    rows = [_view_buttons(scope, language, source_message)]
    if not compact:
        rows.extend([
            export_buttons(scope, language),
            [InlineKeyboardButton(text=translate("Back", language), callback_data=f"view:{scope}:text:{source_message}", style="primary")],
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def item_keyboard(item_id: str, language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=translate("Text Only", language), callback_data=f"view:item-{item_id}:text", style="primary"),
            InlineKeyboardButton(text=translate("Image Only", language), callback_data=f"view:item-{item_id}:image", style="primary"),
            InlineKeyboardButton(text=translate("Image + Text", language), callback_data=f"view:item-{item_id}:both", style="success"),
        ],
        export_buttons(f"item-{item_id}", language),
        [InlineKeyboardButton(text=translate("View Details", language), callback_data=f"item:{item_id}", style="primary")],
        [InlineKeyboardButton(text=translate("Back to Rates", language), callback_data="rates:all", style="primary"), InlineKeyboardButton(text=translate("Back", language), callback_data="home", style="primary")],
    ])

def price_detail_keyboard(item_id: str, language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        export_buttons(f"item-{item_id}", language),
        [InlineKeyboardButton(text=translate("Back", language), callback_data="home", style="primary")],
    ])

def help_keyboard(page: int, language: str = "en") -> InlineKeyboardMarkup:
    navigation = []
    if page > 1:
        navigation.append(InlineKeyboardButton(text=translate("Previous", language), callback_data=f"help:{page - 1}", style="primary"))
    if page < 3:
        navigation.append(InlineKeyboardButton(text=translate("Next", language), callback_data=f"help:{page + 1}", style="primary"))
    return InlineKeyboardMarkup(inline_keyboard=[
        navigation,
        [InlineKeyboardButton(text=translate("Back", language), callback_data="home", style="primary")],
    ])

def language_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="English", callback_data="lang:en", style="primary"),
            InlineKeyboardButton(text="فارسی", callback_data="lang:fa", style="primary"),
        ],
        [InlineKeyboardButton(text=translate("Back", language), callback_data="home", style="primary")],
    ])

def settings_keyboard(language: str, theme: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"{translate('Image Theme', language)}: {translate(theme.title(), language)}",
            callback_data="settings:theme",
            style="primary",
        )],
        [InlineKeyboardButton(text=translate("Back", language), callback_data="home", style="primary")],
    ])

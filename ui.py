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


def button_text(label: str, language: str, icon: str | None = None) -> str:
    translated = translate(label, language)
    return f"{icon} {translated}" if icon else translated


def main_menu(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=button_text("Live Rates", language, "📊"), callback_data="rates:all", style="primary")],
        [InlineKeyboardButton(text=button_text(CATEGORIES["currency"], language, "💱"), callback_data="cat:currency", style="success"), InlineKeyboardButton(text=button_text(CATEGORIES["gold"], language, "🪙"), callback_data="cat:gold", style="success")],
        [InlineKeyboardButton(text=translate(CATEGORIES["coin"], language), callback_data="cat:coin", style="success"), InlineKeyboardButton(text=translate(CATEGORIES["crypto"], language), callback_data="cat:crypto", style="success")],
        [InlineKeyboardButton(text=button_text(CATEGORIES["oil"], language, "🛢️"), callback_data="cat:oil", style="success"), InlineKeyboardButton(text=button_text("Search", language, "🔎"), callback_data="search", style="primary")],
        [InlineKeyboardButton(text=button_text("Convert", language, "🔄"), callback_data="convert", style="primary"), InlineKeyboardButton(text=translate("Help", language), callback_data="help", style="primary")],
        [InlineKeyboardButton(text=translate("Refresh Rates", language), callback_data="rates:refresh", style="success")],
        [InlineKeyboardButton(text=button_text("Language", language, "🌐"), callback_data="language", style="primary")],
    ])

def back_menu(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=translate("Back", language), callback_data="home", style="primary")]
    ])

def item_keyboard(item_id: str, language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=translate("View Details", language), callback_data=f"item:{item_id}", style="primary")],
        [InlineKeyboardButton(text=translate("Back to Rates", language), callback_data="rates:all", style="primary"), InlineKeyboardButton(text=translate("Back", language), callback_data="home", style="primary")],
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

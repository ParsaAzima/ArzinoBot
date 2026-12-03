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

def main_menu(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=translate("Live Rates", language), callback_data="rates:all")],
        [InlineKeyboardButton(text=translate(CATEGORIES["currency"], language), callback_data="cat:currency"), InlineKeyboardButton(text=translate(CATEGORIES["gold"], language), callback_data="cat:gold")],
        [InlineKeyboardButton(text=translate(CATEGORIES["coin"], language), callback_data="cat:coin"), InlineKeyboardButton(text=translate(CATEGORIES["crypto"], language), callback_data="cat:crypto")],
        [InlineKeyboardButton(text=translate(CATEGORIES["oil"], language), callback_data="cat:oil"), InlineKeyboardButton(text=translate("Search", language), callback_data="search")],
        [InlineKeyboardButton(text=translate("Convert", language), callback_data="convert"), InlineKeyboardButton(text=translate("Help", language), callback_data="help")],
        [InlineKeyboardButton(text=translate("Refresh Rates", language), callback_data="rates:refresh")],
        [InlineKeyboardButton(text=translate("Language", language), callback_data="language")],
    ])

def back_menu(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=translate("Back", language), callback_data="home")]])

def item_keyboard(item_id: str, language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=translate("View Details", language), callback_data=f"item:{item_id}")],
        [InlineKeyboardButton(text=translate("Back to Rates", language), callback_data="rates:all"), InlineKeyboardButton(text=translate("Back", language), callback_data="home")],
    ])

def help_keyboard(page: int, language: str = "en") -> InlineKeyboardMarkup:
    navigation = []
    if page > 1:
        navigation.append(InlineKeyboardButton(text=translate("Previous", language), callback_data=f"help:{page - 1}"))
    if page < 3:
        navigation.append(InlineKeyboardButton(text=translate("Next", language), callback_data=f"help:{page + 1}"))
    return InlineKeyboardMarkup(inline_keyboard=[
        navigation,
        [InlineKeyboardButton(text=translate("Back", language), callback_data="home")],
    ])

def language_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="English", callback_data="lang:en"),
            InlineKeyboardButton(text="فارسی", callback_data="lang:fa"),
        ],
        [InlineKeyboardButton(text=translate("Back", language), callback_data="home")],
    ])

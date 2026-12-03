import os
import sqlite3
from contextlib import closing
from pathlib import Path

DATABASE_PATH = Path(os.getenv("LANGUAGE_DB_PATH", Path(__file__).with_name("user_languages.sqlite3")))
SMALL_CAPS = str.maketrans(
    "abcdefghijklmnopqrstuvwxyz",
    "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ",
)

PERSIAN_TEXT = {
    "Currencies": "ارزها",
    "Gold & Metals": "طلا و فلزات",
    "Coins": "سکه",
    "Crypto": "ارز دیجیتال",
    "Oil & Energy": "نفت و انرژی",
    "Live Rates": "قیمت‌های لحظه‌ای",
    "Search": "جست‌وجو",
    "Convert": "تبدیل",
    "Help": "راهنما",
    "Refresh Rates": "به‌روزرسانی قیمت‌ها",
    "Main Menu": "منوی اصلی",
    "Back": "بازگشت",
    "View Details": "جزئیات",
    "Back to Rates": "بازگشت به قیمت‌ها",
    "Previous": "قبلی",
    "Next": "بعدی",
    "Language": "زبان",
    "Settings": "تنظیمات",
    "Image Theme": "تم تصویر",
    "Light": "روشن",
    "Dark": "تیره",
    "Theme updated": "تم تصویر تغییر کرد",
    "Export JSON": "خروجی JSON",
    "Export Markdown": "خروجی Markdown",
    "Export CSV": "خروجی CSV",
    "Asset": "دارایی",
    "Could not create export. Please try again.": "ساخت فایل خروجی ناموفق بود. دوباره تلاش کنید.",
    "Exports are only available in private chat.": "خروجی فایل فقط در گفت‌وگوی خصوصی در دسترس است.",
    "Market Image": "تصویر بازار",
    "Prices are shown in Toman": "قیمت‌ها به تومان هستند",
    "Text Only": "فقط متن",
    "Image Only": "فقط تصویر",
    "Image + Text": "تصویر + متن",
    "Image preview": "پیش‌نمایش تصویر بازار",
    "English": "English",
    "Persian": "فارسی",
    "Choose language": "زبان را انتخاب کنید",
    "Language updated": "زبان با موفقیت تغییر کرد",
    "Unsupported language": "زبان پشتیبانی نمی‌شود",
    "Market moves. Made clear.": "نبض بازار، شفاف و ساده",
    "Currencies  ·  Gold  ·  Crypto  ·  Energy": "ارز  ·  طلا  ·  رمزارز  ·  انرژی",
    "Live rates, useful details, simple conversions.": "قیمت‌های به‌روز، جزئیات کاربردی و تبدیل آسان",
    "Created by Parsa Azima": "سازنده: پارسا عظیما",
    "Choose your market below.": "بازار موردنظرت را انتخاب کن",
    "Getting started": "شروع کار",
    "Browse currencies, gold, coins, crypto, and energy from the menu.": "از منو قیمت ارز، طلا، سکه، رمزارز و انرژی را ببین.",
    "Open Live Rates for a quick market overview.": "برای دیدن خلاصه بازار، قیمت‌های لحظه‌ای را انتخاب کن.",
    "Switch language with the Language button or /language.": "با دکمه زبان یا فرمان ‎/language زبان را تغییر بده.",
    "Prices refresh in the background every 10 minutes by default.": "قیمت‌ها به‌طور پیش‌فرض هر ۱۰ دقیقه به‌روزرسانی می‌شوند.",
    "Prices and group requests": "قیمت‌ها و درخواست در گروه",
    'Ask "price dollar" or "price dollar or euro" for one or more assets.': "برای قیمت یک یا چند دارایی، نام آن‌ها را همراه «قیمت» بفرست.",
    'Use "all currencies" for currency rates, or /rates for a full market overview.': "برای دیدن همه ارزها «همه ارزها» و برای نمای کلی بازار ‎/rates را بفرست.",
    "English and Persian keywords are supported. In groups, use commands or disable privacy with BotFather for ordinary messages.": "عبارت‌های فارسی و انگلیسی پشتیبانی می‌شوند. در گروه، برای دریافت پیام‌های عادی Privacy Mode را از BotFather خاموش کن یا از فرمان‌ها استفاده کن.",
    "Search and conversion": "جست‌وجو و تبدیل",
    'Search with /price usd or a keyword such as "price bitcoin".': "با ‎/price usd یا عبارتی مثل «قیمت بیت‌کوین» جست‌وجو کن.",
    'Convert with "convert 10 usd to toman" or /convert 10 usd to toman.': "برای تبدیل، مثلاً «۱۰ دلار به تومان» یا ‎/convert 10 usd to toman را بفرست.",
    "Persian digits are accepted. Toman is the supported conversion target.": "عددهای فارسی هم پذیرفته می‌شوند. مقصد تبدیل در حال حاضر تومان است.",
    "Market Rates": "قیمت‌های بازار",
    "Currency Rates": "قیمت ارزها",
    "Requested Prices": "قیمت درخواستی",
    "24H": "۲۴ ساعت",
    "Price": "قیمت",
    "24h Change": "تغییر ۲۴ ساعته",
    "24h Low": "کمترین ۲۴ ساعته",
    "24h High": "بیشترین ۲۴ ساعته",
    "Source Spread": "اختلاف منابع",
    "Sources": "تعداد منابع",
    "N/A": "نامشخص",
    "US Dollar": "دلار آمریکا",
    "Tether": "تتر",
    "Euro": "یورو",
    "British Pound": "پوند انگلیس",
    "UAE Dirham": "درهم امارات",
    "Turkish Lira": "لیر ترکیه",
    "Chinese Yuan": "یوآن چین",
    "18K Gold": "طلای ۱۸ عیار",
    "24K Gold": "طلای ۲۴ عیار",
    "Gold Mesghal": "مثقال طلا",
    "Emami Coin": "سکه امامی",
    "Bahar Azadi Coin": "سکه بهار آزادی",
    "Half Coin": "نیم‌سکه",
    "Quarter Coin": "ربع‌سکه",
    "Gram Coin": "سکه گرمی",
    "Bitcoin": "بیت‌کوین",
    "Ethereum": "اتریوم",
    "Solana": "سولانا",
    "XRP": "ریپل",
    "BNB": "بایننس کوین",
    "Dogecoin": "دوج‌کوین",
    "Toncoin": "تون‌کوین",
    "Brent Oil": "نفت برنت",
    "WTI Oil": "نفت WTI",
    "Gold": "طلا",
    "Silver": "نقره",
    "Swiss Franc": "فرانک سوئیس",
    "Japanese Yen": "ین ژاپن",
    "Canadian Dollar": "دلار کانادا",
    "Australian Dollar": "دلار استرالیا",
    "Russian Ruble": "روبل روسیه",
    "Afghan Afghani": "افغانی",
    "Azerbaijani Manat": "منات آذربایجان",
    "No data is currently available.": "فعلاً اطلاعاتی برای این بخش موجود نیست.",
    "Could not load rates. Please try again.": "دریافت قیمت‌ها ناموفق بود. دوباره تلاش کن.",
    "Rates refreshed": "قیمت‌ها به‌روز شدند",
    "Done": "انجام شد",
    "Could not connect to the rates service.": "ارتباط با سرویس قیمت برقرار نشد.",
    "Asset not found.": "دارایی پیدا نشد.",
    "Could not load asset details.": "دریافت جزئیات ناموفق بود.",
    "Send an asset name or ID. Example: bitcoin, usd": "نام دارایی یا شناسه آن را بفرست؛ مثلاً bitcoin یا usd.",
    "No matching assets found.": "دارایی‌ای پیدا نشد.",
    "ID": "شناسه",
    "Search failed. Please try again.": "جست‌وجو ناموفق بود. دوباره تلاش کن.",
    "Send an asset ID. Example: usd or gold-18k": "شناسه دارایی را بفرست؛ مثلاً usd یا gold-18k.",
    "Invalid asset ID. Start the conversion again.": "شناسه دارایی معتبر نیست. تبدیل را دوباره شروع کن.",
    "Send the amount in": "مبلغ را به واحد",
    "Conversion Result": "نتیجه تبدیل",
    "Invalid amount. Send a number only.": "مبلغ معتبر نیست؛ فقط عدد بفرست.",
    "Conversion": "تبدیل",
    "Toman": "تومان",
    "Try: convert 10 usd to toman": "نمونه: convert 10 usd to toman یا ۱۰ دلار به تومان",
    "Conversions to toman are currently supported.": "در حال حاضر تبدیل به تومان پشتیبانی می‌شود.",
    "No toman conversion rate is available for that asset.": "نرخ تبدیل این دارایی به تومان موجود نیست.",
    "No rates are currently available.": "فعلاً قیمتی در دسترس نیست.",
    "Could not retrieve rates right now. Please try again.": "دریافت قیمت‌ها ممکن نشد. دوباره تلاش کن.",
    "Could not create the market image. Please try again.": "ساخت تصویر بازار ناموفق بود. دوباره تلاش کن.",
    "Try: /price usd": "نمونه: ‎/price usd",
    "Help page not found.": "صفحه راهنما پیدا نشد.",
}


def small_caps(text: str) -> str:
    return text.lower().translate(SMALL_CAPS)


def translate(text: str, language: str = "en") -> str:
    if language == "fa":
        return "\u200f" + PERSIAN_TEXT.get(text, text)
    return small_caps(text)


def _connect() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=5)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS user_languages "
        "(user_id INTEGER PRIMARY KEY, language TEXT NOT NULL CHECK(language IN ('en', 'fa')))"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS image_preferences "
        "(user_id INTEGER PRIMARY KEY, theme TEXT NOT NULL CHECK(theme IN ('light', 'dark')))"
    )
    return connection


def get_saved_user_language(user_id: int) -> str | None:
    with closing(_connect()) as connection:
        with connection:
            row = connection.execute(
                "SELECT language FROM user_languages WHERE user_id = ?",
                (user_id,),
            ).fetchone()
    return row[0] if row else None


def get_user_language(user_id: int, telegram_language: str | None = None) -> str:
    saved_language = get_saved_user_language(user_id)
    if saved_language:
        return saved_language
    return "fa" if (telegram_language or "").lower().startswith("fa") else "en"


def set_user_language(user_id: int, language: str) -> None:
    if language not in {"en", "fa"}:
        raise ValueError(f"Unsupported language: {language}")
    with closing(_connect()) as connection:
        with connection:
            connection.execute(
                "INSERT INTO user_languages (user_id, language) VALUES (?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET language = excluded.language",
                (user_id, language),
            )


def get_image_theme(user_id: int) -> str:
    with closing(_connect()) as connection:
        row = connection.execute(
            "SELECT theme FROM image_preferences WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return row[0] if row else "light"


def set_image_theme(user_id: int, theme: str) -> None:
    if theme not in {"light", "dark"}:
        raise ValueError(f"Unsupported image theme: {theme}")
    with closing(_connect()) as connection:
        with connection:
            connection.execute(
                "INSERT INTO image_preferences (user_id, theme) VALUES (?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET theme = excluded.theme",
                (user_id, theme),
            )

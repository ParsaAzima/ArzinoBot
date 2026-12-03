from aiogram import Router, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InputMediaPhoto,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from html import escape
import logging
import re
from api import api
from ui import (
    CATEGORIES,
    CATEGORY_IDS,
    help_keyboard,
    image_mode_keyboard,
    item_keyboard,
    language_keyboard,
    main_menu,
    price_detail_keyboard,
    rates_keyboard,
    settings_keyboard,
)
from formatters import rates_text, detail_text, name_of, price_text, fa_number, change_text
from exporters import EXPORT_FORMATS, format_rates_export
from localization import (
    get_image_theme,
    get_user_language,
    get_saved_user_language,
    set_image_theme,
    set_user_language,
    translate,
)
from market_card import market_card_renderer

router = Router()
logger = logging.getLogger(__name__)

PERSIAN_DIGITS = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)

ASSET_ALIASES = {
    "usd": ("دلار آمریکا", "دلار", "us dollar", "us dollars", "dollar", "dollars", "usd"),
    "eur": ("یورو", "euro", "euros", "eur"),
    "gbp": ("پوند انگلیس", "پوند", "british pound", "pound", "gbp"),
    "cad": ("دلار کانادا", "دلار کانادایی", "canadian dollar", "cad"),
    "aud": ("دلار استرالیا", "دلار استرالیایی", "australian dollar", "aud"),
    "cny": ("یوآن", "یوان", "yuan", "cny"),
    "aed": ("درهم امارات", "درهم", "dirham", "aed"),
    "try": ("لیر ترکیه", "لیر", "turkish lira", "try"),
    "usdt": ("تتر", "tether", "usdt"),
    "btc": ("بیت کوین", "بیتکوین", "bitcoin", "btc"),
    "eth": ("اتریوم", "ethereum", "eth"),
    "gold-18k": ("طلای ۱۸ عیار", "طلای 18 عیار", "طلای ۱۸", "طلای 18", "18k gold", "gold-18k"),
    "gold-24k": ("طلای ۲۴ عیار", "طلای 24 عیار", "طلای ۲۴", "طلای 24", "24k gold", "gold-24k"),
    "gold-mesghal": ("مثقال طلا", "mesghal gold", "gold-mesghal"),
}

PRICE_KEYWORDS = ("قیمت", "نرخ", "price", "rate", "rates")
CONVERT_KEYWORDS = ("تبدیل", "تبدیل کن", "به تومان", "به تومن", "convert", "conversion", "exchange", "to toman", "in toman")
TOMAN_KEYWORDS = ("تومان", "تومن", "toman", "tomans", "irt", "irr")


def normalize_query(text: str) -> str:
    return re.sub(r"\s+", " ", text.translate(PERSIAN_DIGITS).lower()
                  .replace("ي", "ی").replace("ك", "ک")).strip()


def find_assets(query: str, items: list[dict]) -> list[dict]:
    matches = []
    seen = set()
    aliases = [
        (alias, item_id)
        for item_id, names in ASSET_ALIASES.items()
        for alias in names
    ]
    for item in items:
        item_id = item.get("id", "")
        aliases.extend([
            (item_id.replace("-", " "), item_id),
            ((item.get("name") or {}).get("en", ""), item_id),
        ])
    for alias, item_id in sorted(aliases, key=lambda pair: len(pair[0]), reverse=True):
        if not alias or item_id in seen:
            continue
        alias = normalize_query(alias)
        if alias.isascii() and re.search(r"[a-z]", alias):
            found = re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", query)
        else:
            found = alias in query
        if found:
            item = next((candidate for candidate in items if candidate.get("id") == item_id), None)
            if item:
                matches.append(item)
                seen.add(item_id)
    return matches


def requested_rate_scope(query: str) -> str | None:
    currency_phrases = (
        "همه ارز", "تمام ارز", "نرخ ارز", "قیمت ارز",
        "all currencies", "all currency", "exchange rates",
    )
    market_phrases = (
        "all rates", "all assets", "همه قیمت", "تمام قیمت", "نرخ همه",
    )
    if any(phrase in query for phrase in currency_phrases):
        return "currency"
    if any(phrase in query for phrase in market_phrases):
        return "all"
    return None


class SearchState(StatesGroup):
    query = State()

class ConvertState(StatesGroup):
    asset = State()
    amount = State()


def language_for(user) -> str:
    if user is None:
        return "en"
    return get_user_language(user.id, user.language_code)

def is_group_chat(chat) -> bool:
    return getattr(chat, "type", None) in {"group", "supergroup"}

def scope_for_items(items: list[dict]) -> str | None:
    item_ids = [str(item["id"]) for item in items if item.get("id")]
    if not item_ids:
        return None
    if len(item_ids) == 1:
        return f"item-{item_ids[0]}"
    item_id_set = set(item_ids)
    for scope, category_ids in CATEGORY_IDS.items():
        if item_id_set == set(category_ids):
            return scope
    scope = f"set-{','.join(item_ids)}"
    callback_lengths = (
        len(f"view:{scope}:both".encode("utf-8")),
        len(f"export:json:{scope}".encode("utf-8")),
    )
    return scope if max(callback_lengths) <= 64 else None

def snapshot_for_scope(data: dict, scope: str, language: str) -> tuple[list[dict], str]:
    if scope == "all":
        return (
            [item for item in data["items"] if item.get("price") is not None and item.get("unit") == "IRT"][:30],
            "Market Image",
        )
    if scope not in CATEGORY_IDS:
        if scope.startswith("item-"):
            item_id = scope.removeprefix("item-")
            item = next((entry for entry in data["items"] if entry.get("id") == item_id), None)
            if item is not None and item.get("price") is not None:
                return [item], name_of(item, language)
        if scope.startswith("set-"):
            item_ids = set(scope.removeprefix("set-").split(","))
            items = [
                item for item in data["items"]
                if item.get("id") in item_ids and item.get("price") is not None
            ]
            return items, "Requested Prices"
        raise ValueError(f"Unknown market scope: {scope}")
    wanted = set(CATEGORY_IDS[scope])
    return (
        [item for item in data["items"] if item.get("id") in wanted and item.get("price") is not None],
        CATEGORIES[scope],
    )

def image_caption(items: list[dict], title: str, language: str) -> str:
    sections = rates_text(items, title, language).split("\n\n")
    if len("\n\n".join(sections)) <= 1024:
        return "\n\n".join(sections)
    creator = sections[-1]
    included = [sections[0]]
    for section in sections[1:-1]:
        candidate = "\n\n".join([*included, section, "…", creator])
        if len(candidate) > 1024:
            break
        included.append(section)
    return "\n\n".join([*included, "…", creator])

async def restore_rate_source(call: CallbackQuery, source_ref: str, scope: str, language: str) -> None:
    source_kind, source_id = source_ref.rsplit("-", 1)
    compact = is_group_chat(call.message.chat)
    if not source_id.isdigit():
        raise ValueError("Invalid source message reference.")
    if source_kind == "home":
        restored_message = await call.bot.send_message(
            chat_id=call.message.chat.id,
            text=welcome_text(language),
            parse_mode="HTML",
            reply_markup=main_menu(language, compact=compact),
        )
    else:
        data = await api.get_all()
        items, title = snapshot_for_scope(data, scope, language)
        restored_message = await call.bot.send_message(
            chat_id=call.message.chat.id,
            text=rates_text(items, title, language),
            parse_mode="HTML",
            reply_markup=rates_keyboard(language, scope, compact=compact),
        )
    try:
        await call.message.delete()
    except Exception:
        logger.exception("Could not delete the old market image after restoring text.")
        try:
            await restored_message.delete()
        except Exception:
            logger.exception("Could not remove the replacement text after failing to delete the image.")
        raise


async def edit_callback_message(
    call: CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup,
) -> None:
    try:
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=reply_markup)
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise

def welcome_text(language: str = "en") -> str:
    return ("\u200f" if language == "fa" else "") + (
        "<b>ᴀʀᴢɪɴᴏ</b>\n"
        f"<i>{translate('Market moves. Made clear.', language)}</i>\n\n"
        f"{translate('Currencies  ·  Gold  ·  Crypto  ·  Energy', language)}\n"
        f"{translate('Live rates, useful details, simple conversions.', language)}\n\n"
        f"<i>{translate('Created by Parsa Azima', language)}</i>\n\n"
        f"<b>{translate('Choose your market below.', language)}</b>"
    )


def help_page_text(page: int, language: str = "en") -> str:
    pages = {
        1: (
            "Getting started",
            (
                "Browse currencies, gold, coins, crypto, and energy from the menu.",
                "Open Live Rates for a quick market overview.",
                "Switch language with the Language button or /language.",
                "Prices refresh in the background every 10 minutes by default.",
            ),
        ),
        2: (
            "Prices and group requests",
            (
                'Ask "price dollar" or "price dollar or euro" for one or more assets.',
                'Use "all currencies" for currency rates, or /rates for a full market overview.',
                "English and Persian keywords are supported. In groups, use commands or disable privacy with BotFather for ordinary messages.",
            ),
        ),
        3: (
            "Search and conversion",
            (
                'Search with /price usd or a keyword such as "price bitcoin".',
                'Convert with "convert 10 usd to toman" or /convert 10 usd to toman.',
                "Persian digits are accepted. Toman is the supported conversion target.",
            ),
        ),
    }
    title, descriptions = pages[page]
    lines = [f"<b>ᴀʀᴢɪɴᴏ  ·  {translate('Help', language)} {page}/3</b>", f"<b>{translate(title, language)}</b>"]
    lines.extend(f"• {translate(description, language)}" for description in descriptions)
    lines.append(f"<i>{translate('Created by Parsa Azima', language)}</i>")
    return ("\u200f" if language == "fa" else "") + "\n\n".join(lines)

def settings_text(theme: str, language: str = "en") -> str:
    return (
        f"<b>ᴀʀᴢɪɴᴏ  ·  {translate('Settings', language)}</b>\n\n"
        f"{translate('Image Theme', language)}: <b>{translate(theme.title(), language)}</b>"
    )


async def home(message: Message):
    language = language_for(message.from_user)
    await message.answer(
        welcome_text(language),
        parse_mode="HTML",
        reply_markup=main_menu(language, compact=is_group_chat(message.chat)),
    )

@router.message(CommandStart())
async def start(message: Message):
    if message.from_user and (
        get_saved_user_language(message.from_user.id) or is_group_chat(message.chat)
    ):
        await home(message)
        return
    await message.answer(
        "Choose your language\n\u200fزبان را انتخاب کنید",
        reply_markup=language_keyboard(),
    )

@router.message(Command("help"))
async def help_command(message: Message):
    language = language_for(message.from_user)
    await message.answer(
        help_page_text(1, language),
        parse_mode="HTML",
        reply_markup=help_keyboard(1, language),
    )

@router.message(Command("language", "lang"))
async def language_command(message: Message):
    language = language_for(message.from_user)
    await message.answer(
        translate("Choose language", language),
        reply_markup=language_keyboard(language),
    )

@router.message(Command("settings"))
async def settings_command(message: Message):
    language = language_for(message.from_user)
    theme = get_image_theme(message.from_user.id)
    await message.answer(
        settings_text(theme, language),
        parse_mode="HTML",
        reply_markup=settings_keyboard(language, theme),
    )

@router.callback_query(F.data == "home")
async def go_home(call: CallbackQuery):
    language = language_for(call.from_user)
    await edit_callback_message(
        call,
        welcome_text(language),
        main_menu(language, compact=is_group_chat(call.message.chat)),
    )
    await call.answer()

@router.callback_query(F.data == "language")
async def language_picker(call: CallbackQuery):
    language = language_for(call.from_user)
    await call.message.edit_text(
        translate("Choose language", language),
        reply_markup=language_keyboard(language),
    )
    await call.answer()

@router.callback_query(F.data == "settings")
async def settings_page(call: CallbackQuery):
    language = language_for(call.from_user)
    theme = get_image_theme(call.from_user.id)
    await call.message.edit_text(
        settings_text(theme, language),
        parse_mode="HTML",
        reply_markup=settings_keyboard(language, theme),
    )
    await call.answer()

@router.callback_query(F.data == "settings:theme")
async def toggle_image_theme(call: CallbackQuery):
    language = language_for(call.from_user)
    theme = "dark" if get_image_theme(call.from_user.id) == "light" else "light"
    set_image_theme(call.from_user.id, theme)
    await call.message.edit_text(
        settings_text(theme, language),
        parse_mode="HTML",
        reply_markup=settings_keyboard(language, theme),
    )
    await call.answer(translate("Theme updated", language))

@router.callback_query(F.data.startswith("lang:"))
async def language_selected(call: CallbackQuery):
    language = call.data.split(":", 1)[1]
    if language not in {"en", "fa"}:
        await call.answer(translate("Unsupported language", language_for(call.from_user)), show_alert=True)
        return
    set_user_language(call.from_user.id, language)
    await edit_callback_message(
        call,
        welcome_text(language),
        main_menu(language, compact=is_group_chat(call.message.chat)),
    )
    await call.answer(translate("Language updated", language))

@router.callback_query(F.data.startswith("cat:"))
async def category(call: CallbackQuery):
    language = language_for(call.from_user)
    category_id = call.data.split(":", 1)[1]
    try:
        data = await api.get_all()
        wanted = set(CATEGORY_IDS.get(category_id, []))
        items = [x for x in data["items"] if x.get("id") in wanted and x.get("price") is not None]
        if not items:
            await call.answer(translate("No data is currently available.", language), show_alert=True)
        else:
            await edit_callback_message(
                call,
                rates_text(items, CATEGORIES[category_id], language),
                rates_keyboard(language, category_id, compact=is_group_chat(call.message.chat)),
            )
            await call.answer()
    except Exception:
        await call.answer(translate("Could not load rates. Please try again.", language), show_alert=True)

@router.callback_query(F.data.in_({"rates:all", "rates:refresh"}))
async def all_rates(call: CallbackQuery):
    language = language_for(call.from_user)
    try:
        data = await api.get_all(force=call.data.endswith("refresh"))
        items = [x for x in data["items"] if x.get("price") is not None and x.get("unit") == "IRT"][:30]
        await edit_callback_message(
            call,
            rates_text(items, language=language),
            rates_keyboard(language, compact=is_group_chat(call.message.chat)),
        )
        await call.answer(translate("Rates refreshed", language) if call.data.endswith("refresh") else translate("Done", language))
    except Exception:
        await call.answer(translate("Could not connect to the rates service.", language), show_alert=True)

@router.callback_query(F.data.startswith("export:"))
async def export_rates_callback(call: CallbackQuery):
    language = language_for(call.from_user)
    if is_group_chat(call.message.chat):
        await call.answer(translate("Exports are only available in private chat.", language), show_alert=True)
        return
    parts = call.data.split(":", 2)
    if len(parts) != 3 or parts[1] not in EXPORT_FORMATS:
        await call.answer(translate("Could not create export. Please try again.", language), show_alert=True)
        return

    file_format, scope = parts[1], parts[2]
    try:
        data = await api.get_all()
        items, title = snapshot_for_scope(data, scope, language)
        if not items:
            await call.answer(translate("No rates are currently available.", language), show_alert=True)
            return

        content = format_rates_export(items, title, language, file_format)
        encoding = "utf-8-sig" if file_format == "csv" else "utf-8"
        safe_scope = re.sub(r"[^a-zA-Z0-9_-]+", "-", scope).strip("-") or "market"
        filename = f"arzino-{safe_scope}.{EXPORT_FORMATS[file_format]}"
        await call.message.answer_document(
            BufferedInputFile(content.encode(encoding), filename=filename),
            caption=translate(f"Export {file_format.upper() if file_format != 'md' else 'Markdown'}", language),
        )
        await call.answer()
    except Exception:
        logger.exception("Could not export the requested market data.")
        await call.answer(translate("Could not create export. Please try again.", language), show_alert=True)

@router.callback_query(F.data.startswith("image:"))
async def market_image(call: CallbackQuery):
    scope = call.data.split(":", 1)[1]
    source_kind = "home" if scope == "all" else "rates"
    await show_market_view(call, scope, "image", f"{source_kind}-{call.message.message_id}")

@router.callback_query(F.data.startswith("view:"))
async def market_view_callback(call: CallbackQuery):
    parts = call.data.split(":")
    if len(parts) not in {3, 4}:
        await call.answer(translate("No data is currently available.", language_for(call.from_user)), show_alert=True)
        return
    source_ref = (
        f"home-{call.message.message_id}"
        if len(parts) == 4 and parts[3] == "home"
        else parts[3] if len(parts) == 4 else f"rates-{call.message.message_id}"
    )
    await show_market_view(call, parts[1], parts[2], source_ref)

async def show_market_view(call: CallbackQuery, scope: str, mode: str, source_ref: str):
    language = language_for(call.from_user)
    if mode not in {"text", "image", "both"}:
        await call.answer(translate("No data is currently available.", language), show_alert=True)
        return

    callback_answered = False
    stage = "load rates"
    try:
        if call.message.photo and mode == "text":
            await call.answer()
            callback_answered = True
            await restore_rate_source(call, source_ref, scope, language)
            return

        data = await api.get_all()
        items, title = snapshot_for_scope(data, scope, language)
        if not items:
            await call.answer(translate("No rates are currently available.", language), show_alert=True)
            return

        if mode == "text":
            await edit_callback_message(
                call,
                rates_text(items, title, language),
                rates_keyboard(language, scope, compact=is_group_chat(call.message.chat)),
            )
            await call.answer()
            return

        await call.answer()
        callback_answered = True
        theme = get_image_theme(call.from_user.id)
        stage = "render market image"
        image = await market_card_renderer.get_image(items, language, title, theme)
        caption = image_caption(items, title, language) if mode == "both" else None
        compact = is_group_chat(call.message.chat)
        keyboard = image_mode_keyboard(scope, source_ref, language, compact=compact)
        media = InputMediaPhoto(
            media=BufferedInputFile(image, filename="arzino-market.png"),
            caption=caption,
            parse_mode="HTML" if caption else None,
        )
        stage = "send market image"
        if call.message.photo:
            await call.message.edit_media(media=media, reply_markup=keyboard)
        else:
            sent_photo = await call.message.answer_photo(
                photo=BufferedInputFile(image, filename="arzino-market.png"),
                caption=caption,
                parse_mode="HTML" if caption else None,
                reply_markup=keyboard,
            )
            stage = "remove source message"
            try:
                await call.message.delete()
            except Exception:
                logger.exception("Could not delete the source text after sending a market image.")
                try:
                    await sent_photo.delete()
                except Exception:
                    logger.exception("Could not remove the market image after failing to delete its source text.")
                raise
    except Exception as exc:
        if isinstance(exc, TelegramBadRequest) and "message is not modified" in str(exc).lower():
            if not callback_answered:
                await call.answer()
            return

        logger.exception(
            "Could not %s (scope=%s, mode=%s).",
            stage,
            scope,
            mode,
        )
        if callback_answered:
            error_text = translate("Could not create the market image. Please try again.", language)
            try:
                if call.message.photo:
                    await call.message.edit_caption(
                        caption=error_text,
                        reply_markup=image_mode_keyboard(
                            scope,
                            source_ref,
                            language,
                            compact=is_group_chat(call.message.chat),
                        ),
                    )
                else:
                    await call.message.edit_text(
                        error_text,
                        reply_markup=rates_keyboard(
                            language,
                            scope,
                            compact=is_group_chat(call.message.chat),
                        ),
                    )
            except Exception:
                logger.exception("Could not show the market-view error.")
        else:
            await call.answer(translate("Could not load rates. Please try again.", language), show_alert=True)

@router.callback_query(F.data.startswith("item:"))
async def item_detail(call: CallbackQuery):
    language = language_for(call.from_user)
    item_id = call.data.split(":", 1)[1]
    try:
        item = await api.get_item(item_id)
        if not item:
            await call.answer(translate("Asset not found.", language), show_alert=True)
        else:
            reply_markup = (
                rates_keyboard(language, f"item-{item_id}", compact=True)
                if is_group_chat(call.message.chat)
                else price_detail_keyboard(item_id, language)
            )
            await edit_callback_message(call, detail_text(item, language), reply_markup)
            await call.answer()
    except Exception:
        await call.answer(translate("Could not load asset details.", language), show_alert=True)

@router.callback_query(F.data == "search")
async def search_start(call: CallbackQuery, state: FSMContext):
    language = language_for(call.from_user)
    await state.set_state(SearchState.query)
    await call.message.answer(translate("Send an asset name or ID. Example: bitcoin, usd", language))
    await call.answer()

@router.message(SearchState.query)
async def search_result(message: Message, state: FSMContext):
    language = language_for(message.from_user)
    query = normalize_query(message.text or "")
    await state.clear()
    try:
        data = await api.get_all()
        found = [
            item for item in data["items"]
            if query in item.get("id", "").lower()
            or query in (item.get("name") or {}).get("en", "").lower()
            or query in (item.get("name") or {}).get("fa", "").lower()
            or query in name_of(item, language).lower()
        ]
        if not found:
            await message.answer(
                translate("No matching assets found.", language),
                reply_markup=main_menu(language, compact=is_group_chat(message.chat)),
            )
            return
        found = found[:10]
        if is_group_chat(message.chat):
            scope = scope_for_items(found)
            await message.answer(
                rates_text(found, "Requested Prices", language),
                parse_mode="HTML",
                reply_markup=rates_keyboard(language, scope, compact=True) if scope else None,
            )
            return
        for item in found:
            asset_id = escape(item["id"])
            if language == "fa":
                asset_id = f"\u2066{asset_id}\u2069"
            await message.answer(
                f"<b>{escape(name_of(item, language))}</b>\n"
                f"{translate('ID', language)}: <code>{asset_id}</code>\n"
                f"{translate('Price', language)}: {escape(price_text(item, language))}\n"
                f"{translate('24h Change', language)}: {escape(change_text(item.get('change_pct'), language))}",
                parse_mode="HTML",
                reply_markup=item_keyboard(item["id"], language),
            )
    except Exception:
        await message.answer(
            translate("Search failed. Please try again.", language),
            reply_markup=main_menu(language, compact=is_group_chat(message.chat)),
        )

@router.callback_query(F.data == "convert")
async def convert_start(call: CallbackQuery, state: FSMContext):
    language = language_for(call.from_user)
    await state.set_state(ConvertState.asset)
    await call.message.answer(translate("Send an asset ID. Example: usd or gold-18k", language))
    await call.answer()

@router.message(ConvertState.asset)
async def convert_asset(message: Message, state: FSMContext):
    language = language_for(message.from_user)
    asset = (message.text or "").strip().lower()
    item = await api.get_item(asset)
    if not item or not item.get("price"):
        await message.answer(
            translate("Invalid asset ID. Start the conversion again.", language),
            reply_markup=main_menu(language, compact=is_group_chat(message.chat)),
        )
        await state.clear()
        return
    await state.update_data(asset=asset)
    await state.set_state(ConvertState.amount)
    unit = translate("Toman", language) if item.get("unit") == "IRT" else f"\u2066{item.get('unit', '')}\u2069"
    await message.answer(f"{translate('Send the amount in', language)} {escape(unit)}.")

@router.message(ConvertState.amount)
async def convert_amount(message: Message, state: FSMContext):
    language = language_for(message.from_user)
    try:
        amount = float(normalize_query(message.text or "").replace(",", "").replace("٬", ""))
        data = await state.get_data()
        item = await api.get_item(data["asset"])
        total = amount * float(item["price"])
        unit = translate("Toman", language) if item.get("unit") == "IRT" else f"\u2066{item.get('unit', '')}\u2069"
        await message.answer(
            f"<b>{translate('Conversion Result', language)}</b>\n"
            f"{fa_number(amount, language)} × {fa_number(item['price'], language)}\n\n"
            f"<b>{fa_number(total, language)} {escape(unit)}</b>",
            parse_mode="HTML",
            reply_markup=main_menu(language, compact=is_group_chat(message.chat)),
        )
    except (ValueError, TypeError, KeyError):
        await message.answer(translate("Invalid amount. Send a number only.", language))
    finally:
        await state.clear()

@router.callback_query(F.data == "help")
async def help_callback(call: CallbackQuery):
    language = language_for(call.from_user)
    await call.message.edit_text(
        help_page_text(1, language),
        parse_mode="HTML",
        reply_markup=help_keyboard(1, language),
    )
    await call.answer()


@router.callback_query(F.data.startswith("help:"))
async def help_page_callback(call: CallbackQuery):
    language = language_for(call.from_user)
    try:
        page = int(call.data.split(":", 1)[1])
        if page not in (1, 2, 3):
            raise ValueError("Invalid help page")
    except ValueError:
        await call.answer(translate("Help page not found.", language), show_alert=True)
        return
    await replace_or_send(call, help_page_text(page, language), help_keyboard(page, language))
    await call.answer()


@router.message(F.text)
async def keyword_query(message: Message):
    language = language_for(message.from_user)
    raw_text = (message.text or "").strip()
    command = re.match(r"^/([a-z]+)(?:@[a-z0-9_]+)?(?:\s+(.*))?$", raw_text, re.IGNORECASE)
    force_rates = False
    force_price = False
    force_convert = False

    if command:
        command_name = command.group(1).lower()
        if command_name not in {"rates", "rate", "price", "convert"}:
            return
        query = normalize_query(command.group(2) or "")
        force_rates = command_name in {"rates", "rate"} and not query
        force_price = command_name == "price"
        force_convert = command_name == "convert"
    else:
        query = normalize_query(raw_text)

    conversion_requested = force_convert or any(word in query for word in CONVERT_KEYWORDS)
    rate_scope = "all" if force_rates else requested_rate_scope(query)
    has_price_keyword = force_price or any(word in query for word in PRICE_KEYWORDS)

    if not conversion_requested and rate_scope is None and not has_price_keyword:
        return

    try:
        data = await api.get_all()
        items = data["items"]

        if conversion_requested:
            number = re.search(r"(?<![\w])(\d+(?:[.,]\d+)?)", query)
            found = find_assets(query, items)
            target_is_toman = any(word in query for word in TOMAN_KEYWORDS)
            if not number or not found:
                await message.reply(translate("Try: convert 10 usd to toman", language))
                return
            if not target_is_toman:
                await message.reply(translate("Conversions to toman are currently supported.", language))
                return

            item = found[0]
            amount = float(number.group(1).replace(",", ""))
            if item.get("unit") == "IRT":
                rate = item.get("price")
            else:
                rate = item.get("price_irt")
            if rate is None:
                await message.reply(translate("No toman conversion rate is available for that asset.", language))
                return

            result = amount * float(rate)
            await message.reply(
                ("\u200f" if language == "fa" else "")
                + f"<b>ᴀʀᴢɪɴᴏ  ·  {translate('Conversion', language)}</b>\n"
                f"{fa_number(amount, language)} {escape(name_of(item, language))} ≈ "
                f"<b>{fa_number(result, language)} {translate('Toman', language)}</b>",
                parse_mode="HTML",
            )
            return

        if rate_scope:
            if rate_scope == "currency":
                wanted = set(CATEGORY_IDS["currency"])
                selected = [item for item in items if item.get("id") in wanted and item.get("price") is not None]
                title = "Currency Rates"
            else:
                selected = [item for item in items if item.get("price") is not None and item.get("unit") == "IRT"][:30]
                title = "Market Rates"
            if not selected:
                await message.reply(translate("No rates are currently available.", language))
                return
            await message.reply(
                rates_text(selected, title, language),
                parse_mode="HTML",
                reply_markup=rates_keyboard(
                    language,
                    rate_scope,
                    compact=is_group_chat(message.chat),
                ),
            )
            return

        found = find_assets(query, items)
        if found:
            view_scope = scope_for_items(found)
            await message.reply(
                rates_text(found, "Requested Prices", language),
                parse_mode="HTML",
                reply_markup=(
                    rates_keyboard(language, view_scope, compact=is_group_chat(message.chat))
                    if view_scope
                    else None
                ),
            )
        elif force_price:
            await message.reply(translate("Try: /price usd", language))
    except Exception:
        logger.exception("Keyword rate request failed.")
        await message.reply(translate("Could not retrieve rates right now. Please try again.", language))

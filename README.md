# Arzino Telegram Bot

Arzino is a bilingual English/Persian Telegram bot for currency, gold, coin, crypto, and energy prices. English uses Unicode small caps; Persian messages are right-to-left with Persian asset names and numerals. Created by Parsa Azima.

## Features

- Inline menus for asset categories
- Colored inline buttons using Telegram Bot API button styles
- Readable text-based price lists (no tables or custom emoji)
- Export current market prices as JSON, Markdown, or CSV
- Search by English asset name or ID
- English and Persian keyword requests in private chats and groups
- Compact group replies with text/image view controls only (no exports or back buttons)
- Per-user language selection, stored in SQLite across restarts
- Per-user light/dark theme for market images
- Price lookups, currency lists, and conversions to toman
- Price details, daily changes, and amount conversion
- Generate and send a clean, bilingual market-price image
- Pre-render and cache images for market sections after each rate refresh
- Direct link to the source repository in the main menu
- Background rate refresh with cached responses

## Setup

### Ubuntu

Clone the repository and run the installer as root. It installs Python dependencies, asks for the bot token if `.env` does not already contain one, creates a systemd service, and starts the bot:

```bash
git clone https://github.com/ParsaAzima/ArzinoBot.git
cd ArzinoBot
sudo bash install_ubuntu.sh
```

Check or follow the service logs:

```bash
sudo systemctl status arzino-bot
sudo journalctl -u arzino-bot -f
```

The service starts on boot and restarts after failures. The installer stores language and image-theme preferences under `/var/lib/arzino-bot/`.
It also installs Chromium and its system dependencies for market-image rendering.

### Windows

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
```

Copy `.env.example` to `.env` and set your Telegram bot token:

```env
BOT_TOKEN=123456:YOUR_TOKEN
API_URL=https://nerkhara.com/api/v1/latest.json
REFRESH_INTERVAL=600
REQUEST_TIMEOUT=15
```

`API_URL` selects the rates endpoint. `REFRESH_INTERVAL` is the background refresh interval in seconds (default: 600). `CACHE_TTL` remains supported as a legacy alias if `REFRESH_INTERVAL` is unset.

Run the bot:

```powershell
python main.py
```

Rate lists offer text, image, and combined views, plus downloadable JSON, Markdown, and CSV exports. Images for every non-empty market section, both languages, and both themes are pre-rendered after each API refresh and saved under `market_images/` for fast reuse. Market cards include local vector flags and asset icons; the image theme can be changed under **Settings**. The image layout uses larger prices and a two-column grid for mobile readability. English views clearly state that prices are shown in Toman. The Dana font is optional: place licensed `dana-regular.woff2`, `dana-medium.woff2`, and `dana-bold.woff2` files in `dana/woff2/`; otherwise the renderer uses system fonts. Font files and generated images are excluded from Git.

## Group keyword requests

Add the bot to a group and use phrases such as:

- `قیمت دلار` or `price euro`
- `نرخ ارز همه ارزها` or `all currencies`
- `۱۰ دلار تبدیل به تومان` or `convert 10 usd to toman`

Commands also work when Telegram group privacy mode is enabled: `/rates`, `/price usd`, and `/convert 10 usd to toman`. To let the bot react to ordinary group messages without a command or mention, disable group privacy for the bot through @BotFather (`/setprivacy`).

Use the **Language** menu button or `/language` to choose English or Persian. Use **Settings** or `/settings` to switch the market-image theme. Preferences are stored in `user_languages.sqlite3` beside the application; set `LANGUAGE_DB_PATH` to use another location.

## Telegram bot profile

The bot's welcome message and branding are set to Arzino, created by Parsa Azima. Change the Telegram display name and username separately through [@BotFather](https://t.me/BotFather); these profile settings cannot be changed by this application.

## Rates API

By default, the bot reads `https://nerkhara.com/api/v1/latest.json`. IRT prices are displayed in toman.

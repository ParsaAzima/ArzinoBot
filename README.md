# Arzino Telegram Bot

Arzino is a bilingual English/Persian Telegram bot for currency, gold, coin, crypto, and energy prices. English uses Unicode small caps; Persian messages are right-to-left with Persian asset names and numerals. Created by Parsa Azima.

## Features

- Inline menus for asset categories
- Colored inline buttons using Telegram Bot API button styles
- A small set of standard emoji icons on relevant actions
- Readable text-based price lists (no tables or custom emoji)
- Search by English asset name or ID
- English and Persian keyword requests in private chats and groups
- Per-user language selection, stored in SQLite across restarts
- Price lookups, currency lists, and conversions to toman
- Price details, daily changes, and amount conversion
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

The service starts on boot and restarts after failures. The installer stores language preferences under `/var/lib/arzino-bot/`.

### Windows

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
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

## Group keyword requests

Add the bot to a group and use phrases such as:

- `قیمت دلار` or `price euro`
- `نرخ ارز همه ارزها` or `all currencies`
- `۱۰ دلار تبدیل به تومان` or `convert 10 usd to toman`

Commands also work when Telegram group privacy mode is enabled: `/rates`, `/price usd`, and `/convert 10 usd to toman`. To let the bot react to ordinary group messages without a command or mention, disable group privacy for the bot through @BotFather (`/setprivacy`).

Use the **Language** menu button or `/language` to choose English or Persian. Preferences are stored in `user_languages.sqlite3` beside the application; set `LANGUAGE_DB_PATH` to use another location.

## Telegram bot profile

The bot's welcome message and branding are set to Arzino, created by Parsa Azima. Change the Telegram display name and username separately through [@BotFather](https://t.me/BotFather); these profile settings cannot be changed by this application.

## Rates API

By default, the bot reads `https://nerkhara.com/api/v1/latest.json`. IRT prices are displayed in toman.

import asyncio
import logging
from typing import Any
import aiohttp
from config import settings

logger = logging.getLogger(__name__)

class NerkhAraAPI:
    def __init__(self) -> None:
        self._data: dict[str, Any] | None = None
        self._lock = asyncio.Lock()

    async def get_all(self, force: bool = False) -> dict[str, Any]:
        if not force and self._data is not None:
            return self._data

        async with self._lock:
            if not force and self._data is not None:
                return self._data
            timeout = aiohttp.ClientTimeout(total=settings.request_timeout)
            headers = {"User-Agent": "ArzinoTelegramBot/1.0"}
            async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                async with session.get(settings.api_url) as response:
                    response.raise_for_status()
                    payload = await response.json(content_type=None)
            if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
                raise ValueError("Invalid API response structure")
            self._data = payload
            return payload

    async def refresh_periodically(self) -> None:
        while True:
            try:
                await self.get_all(force=True)
                logger.info("Rates refreshed successfully.")
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Background rate refresh failed.")
            await asyncio.sleep(settings.refresh_interval)

    async def get_item(self, item_id: str) -> dict[str, Any] | None:
        data = await self.get_all()
        return next((x for x in data["items"] if x.get("id") == item_id), None)

api = NerkhAraAPI()

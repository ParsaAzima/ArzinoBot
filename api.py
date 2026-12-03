import asyncio
import logging
from contextlib import suppress
from typing import Any, Awaitable, Callable
import aiohttp
from config import settings

logger = logging.getLogger(__name__)

class NerkhAraAPI:
    def __init__(self) -> None:
        self._data: dict[str, Any] | None = None
        self._lock = asyncio.Lock()
        self._refresh_callback: Callable[[dict[str, Any]], Awaitable[None]] | None = None
        self._pending_image_data: dict[str, Any] | None = None
        self._image_prepare_task: asyncio.Task | None = None

    def set_refresh_callback(
        self,
        callback: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        self._refresh_callback = callback

    def _queue_image_preparation(self, data: dict[str, Any]) -> None:
        if self._refresh_callback is None:
            return
        self._pending_image_data = data
        if self._image_prepare_task is None or self._image_prepare_task.done():
            self._image_prepare_task = asyncio.create_task(self._prepare_pending_images())

    async def _prepare_pending_images(self) -> None:
        while self._pending_image_data is not None and self._refresh_callback is not None:
            data = self._pending_image_data
            self._pending_image_data = None
            try:
                await self._refresh_callback(data)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Background market-image preparation failed.")

    async def close(self) -> None:
        if self._image_prepare_task is not None:
            self._image_prepare_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._image_prepare_task
            self._image_prepare_task = None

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
            self._queue_image_preparation(payload)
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

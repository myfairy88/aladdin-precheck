import logging
import requests
from popo_sdk import PopoWsClient, EventDispatcher

from config.settings import settings as global_settings

logger = logging.getLogger(__name__)

SEND_MSG_URL = "https://open.popo.netease.com/open-apis/robots/v1/im/send-msg"


class POPOClient:
    def __init__(self, app_key: str, app_secret: str, aes_key: str, bot_name: str = ""):
        self.app_key = app_key
        self.app_secret = app_secret
        self.aes_key = aes_key
        self.bot_name = bot_name or global_settings.popo.bot_name
        self._handlers = []
        self._client: PopoWsClient | None = None
        self._dispatcher = EventDispatcher()
        self._setup_handlers()

    @property
    def sdk(self) -> PopoWsClient:
        if self._client is None:
            raise RuntimeError("POPOClient not started")
        return self._client

    def _setup_handlers(self):
        @self._dispatcher.on_group_at_message
        def _on_group_at(event):
            data = event.event_data
            clean = data.notify.strip()
            clean = clean.replace(f"@{self.bot_name}", "").strip()
            logger.info("[POPO群@] %s from %s", clean, data.from_)
            self._dispatch_to_handlers({
                "type": "group_at",
                "content": clean,
                "group_id": data.session_id,
                "user_id": data.from_,
            })

        @self._dispatcher.on_p2p_message
        def _on_p2p(event):
            data = event.event_data
            logger.info("[POPO私聊] %s from %s", data.notify, data.from_)
            self._dispatch_to_handlers({
                "type": "p2p",
                "content": data.notify.strip(),
                "group_id": "",
                "user_id": data.from_,
            })

    def _dispatch_to_handlers(self, msg: dict):
        import asyncio
        for handler in self._handlers:
            asyncio.run(handler(msg))

    def on_message(self, handler):
        self._handlers.append(handler)

    def connect(self):
        self._client = PopoWsClient(
            app_key=self.app_key,
            app_secret=self.app_secret,
            aes_key=self.aes_key,
            event_dispatcher=self._dispatcher,
        )
        logger.info("POPO client starting (app_key=%s...)", self.app_key[:8])
        self._client.start()

    async def disconnect(self):
        if self._client:
            self._client.stop()
        logger.info("POPO client disconnected")

    async def send_message(self, group_id: str, content: str):
        if not self._client:
            logger.warning("POPO not connected, message not sent")
            return
        token = self._client._token_manager.get_access_token()
        payload = {
            "receiver": group_id,
            "msgType": "text",
            "message": {"content": content},
        }
        headers = {
            "Content-Type": "application/json",
            "Open-Access-Token": token,
        }
        resp = requests.post(SEND_MSG_URL, json=payload, headers=headers, timeout=10)
        result = resp.json()
        if result.get("errcode") != 0:
            logger.error("POPO send failed: %s", result)
        else:
            logger.info("[POPO] → %s: %s", group_id, content[:100])

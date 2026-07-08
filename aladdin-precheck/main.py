import logging
import threading
from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI
from config.settings import settings
from popo.client import POPOClient
from popo.message_service import MessageService
from popo.handler import handle_message
from web.routes import router
from models.schema import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

msg_service: MessageService | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global msg_service
    init_db()

    popo = POPOClient(
        app_key=settings.popo.app_key,
        app_secret=settings.popo.app_secret,
        aes_key=settings.popo.aes_key,
    )
    msg_service = MessageService(popo)

    async def on_msg(raw: dict):
        await handle_message(raw, msg_service)

    popo.on_message(on_msg)
    threading.Thread(target=popo.connect, daemon=True).start()

    app.state.popo = popo
    app.state.msg_service = msg_service
    yield


app = FastAPI(title="阿拉丁发布前置检查框架", lifespan=lifespan)
app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)

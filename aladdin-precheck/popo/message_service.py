import logging
from popo.client import POPOClient
from popo.command import CheckCommand
from config.settings import settings

logger = logging.getLogger(__name__)


class MessageService:
    def __init__(self, popo: POPOClient):
        self.popo = popo

    async def send_summary(self, group_id: str, text: str):
        await self.popo.send_message(group_id, text)

    def get_on_duty(self, project: str) -> list[str]:
        proj = settings.projects.get(project)
        if proj:
            return proj.on_duty
        return []

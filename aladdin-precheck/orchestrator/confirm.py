import logging
from sqlalchemy.orm import Session
from sqlalchemy import select
from models.schema import CheckRecord, DeploymentLog, engine
from config.settings import settings
from popo.message_service import MessageService

logger = logging.getLogger(__name__)


async def confirm_release(report_id: str, user_id: str, msg_service: MessageService,
                          group_id: str) -> str:
    with Session(engine) as session:
        record = session.get(CheckRecord, report_id)
        if not record:
            return "未找到该检查记录"

        if record.status not in ("reviewed",):
            return f"当前状态为 {record.status}，无法确认"

        on_duty = settings.projects.get(record.project, None)
        if on_duty and user_id not in on_duty.on_duty:
            duty_str = " ".join(f"@{u}" for u in on_duty.on_duty)
            return f"仅值周人员可确认发布，当前值周：{duty_str}"

        record.status = "confirmed"
        session.commit()

    logger.info("Release confirmed: %s by %s", report_id, user_id)
    await msg_service.send_summary(group_id, f"发布已确认，正在触发阿拉丁... (报告 #{report_id})")
    return f"发布已确认 (报告 #{report_id})"


def check_permission(project: str, user_id: str) -> bool:
    proj = settings.projects.get(project)
    if not proj:
        return False
    return user_id in proj.on_duty

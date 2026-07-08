import logging
import httpx
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from config.settings import settings
from models.schema import DeploymentLog, engine

logger = logging.getLogger(__name__)


async def trigger_aladdin(project: str, baseline_rev: int, target_rev: int) -> bool:
    payload = {
        "project": project,
        "baseline_rev": baseline_rev,
        "target_rev": target_rev,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.aladdin.token}",
    }
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                settings.aladdin.api_url,
                headers=headers,
                json=payload,
            )
        if resp.status_code == 200:
            logger.info("Aladdin triggered: %s r%d→r%d", project, baseline_rev, target_rev)
            return True
        logger.error("Aladdin returned %d: %s", resp.status_code, resp.text[:200])
        return False
    except Exception as e:
        logger.error("Aladdin trigger failed: %s", e)
        return False


def record_deployment(project: str, baseline_rev: int, target_rev: int):
    log_entry = DeploymentLog(
        project=project,
        baseline_rev=baseline_rev,
        target_rev=target_rev,
    )
    with Session(engine) as session:
        session.add(log_entry)
        session.commit()
    logger.info("Deployment recorded: %s r%d→r%d", project, baseline_rev, target_rev)

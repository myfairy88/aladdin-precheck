from dataclasses import dataclass, field
from sqlalchemy import select, desc
from models.schema import DeploymentLog, engine
from config.settings import settings


@dataclass
class ChangeAnalysis:
    project: str
    baseline_rev: int
    target_rev: int
    svn_log: str = ""
    diff_text: str = ""
    changed_files: list[str] = field(default_factory=list)
    change_types: dict[str, list[str]] = field(default_factory=dict)
    affected_servers: list[str] = field(default_factory=list)


async def get_baseline_rev(project: str) -> int | None:
    import asyncio
    from sqlalchemy.orm import Session
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _get_baseline_sync, project)


def _get_baseline_sync(project: str) -> int | None:
    from sqlalchemy.orm import Session
    with Session(engine) as session:
        stmt = (
            select(DeploymentLog)
            .where(DeploymentLog.project == project)
            .order_by(desc(DeploymentLog.target_rev))
            .limit(1)
        )
        row = session.execute(stmt).scalar_one_or_none()
        if row:
            return row.target_rev
    return None


def classify_changes(files: list[str], project: str) -> tuple[dict[str, list[str]], list[str]]:
    proj = settings.projects.get(project)
    if not proj:
        return {}, []

    type_map: dict[str, list[str]] = {}
    server_set: set[str] = set()

    for f in files:
        for ct_name, ct_cfg in proj.change_types.items():
            if f.startswith(ct_cfg.get("path", "")):
                type_map.setdefault(ct_name, []).append(f)

        for sv_name, sv_cfg in proj.server_mapping.items():
            if f.startswith(sv_cfg.get("path", "")):
                server_set.add(sv_name)

    return type_map, sorted(server_set)

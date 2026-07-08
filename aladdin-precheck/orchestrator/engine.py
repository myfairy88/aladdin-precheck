import json
import uuid
import logging
from datetime import datetime, timezone
from config.settings import settings
from svn.client import svn_log, svn_diff
from svn.analysis import get_baseline_rev, classify_changes, ChangeAnalysis
from codemaker.client import call_codemaker
from codemaker.docs import load_base_docs
from codemaker.splitter import split_diff, merge_reports
from models.schema import CheckRecord, engine
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

REPORT_BASE_URL = "http://localhost:8080/report"

STATUS_CHECKING = "checking"
STATUS_REVIEWED = "reviewed"
STATUS_CONFIRMED = "confirmed"
STATUS_PUBLISHED = "published"


async def run_check(project: str, target_rev: int, initiator: str = "") -> dict:
    record_id = str(uuid.uuid4())[:8]
    logger.info("Check %s started: project=%s target=r%d", record_id, project, target_rev)

    baseline = await get_baseline_rev(project)
    if baseline is None:
        raise ValueError(f"无法确定 {project} 的基线版本，请手动指定")

    proj = settings.projects.get(project)
    if not proj:
        raise ValueError(f"未找到项目配置: {project}")

    log_text = await svn_log(proj.svn_url, baseline + 1, target_rev)
    diff_text = await svn_diff(proj.svn_url, baseline, target_rev)
    changed_files = _parse_files_from_diff(diff_text)
    change_types, affected_servers = classify_changes(changed_files, project)

    codemaker_result = await _run_codemaker_review(
        project, log_text, diff_text, affected_servers
    )

    change_types_str = json.dumps(change_types, ensure_ascii=False)
    servers_str = json.dumps(affected_servers, ensure_ascii=False)
    cm_report_str = json.dumps(codemaker_result, ensure_ascii=False) if codemaker_result else ""

    record = CheckRecord(
        id=record_id,
        project=project,
        baseline_rev=baseline,
        target_rev=target_rev,
        diff_text=diff_text,
        svn_log=log_text,
        change_types=change_types_str,
        affected_servers=servers_str,
        codemaker_report=cm_report_str,
        status=STATUS_REVIEWED,
        initiator=initiator,
    )

    with Session(engine) as session:
        session.add(record)
        session.commit()

    logger.info("Check %s completed: baseline=r%d target=r%d servers=%s",
                record_id, baseline, target_rev, affected_servers)

    return {
        "id": record_id,
        "project": project,
        "baseline_rev": baseline,
        "target_rev": target_rev,
        "affected_servers": servers_str,
        "change_types": change_types_str,
    }


async def _run_codemaker_review(project: str, log_text: str, diff_text: str,
                                 affected_servers: list[str]) -> dict | None:
    base_docs = load_base_docs()
    if len(diff_text) < settings.diff_split_threshold or len(affected_servers) <= 1:
        prompt = _build_prompt(base_docs, log_text, diff_text)
        return await call_codemaker(prompt)

    splits = split_diff(diff_text, [], affected_servers, project)
    reports = []
    for sv, sv_diff in splits.items():
        prompt = _build_prompt(base_docs, log_text, sv_diff)
        report = await call_codemaker(prompt)
        reports.append(report)

    return merge_reports(reports)


def _build_prompt(docs: str, log_text: str, diff_text: str) -> str:
    parts = []
    if docs:
        parts.append(f"## 基础文档\n{docs}")
    parts.append(f"## 提交记录\n{log_text}")
    parts.append(f"## 代码变更\n{diff_text}")
    parts.append("请审查并输出 JSON。")
    return "\n\n".join(parts)


def _parse_files_from_diff(diff_text: str) -> list[str]:
    files = []
    for line in diff_text.split("\n"):
        if line.startswith("Index: "):
            path = line.removeprefix("Index: ").strip()
            if path not in files:
                files.append(path)
    return files

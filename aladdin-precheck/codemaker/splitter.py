import json
from config.settings import settings


def split_diff(diff_text: str, files: list[str], affected_servers: list[str], project: str) -> dict[str, str]:
    """Split diff by server. Returns {server_name: partial_diff_text}."""
    if not affected_servers or len(affected_servers) == 1:
        return {affected_servers[0] if affected_servers else "__all__": diff_text}

    result: dict[str, str] = {}
    proj = settings.projects.get(project)

    for sv in affected_servers:
        sv_cfg = proj.server_mapping.get(sv) if proj else None
        prefix = sv_cfg.get("path", "") if sv_cfg else ""
        sv_diff = _filter_diff_by_prefix(diff_text, prefix)
        if sv_diff.strip():
            result[sv] = sv_diff

    return result


def _filter_diff_by_prefix(diff_text: str, prefix: str) -> str:
    lines = diff_text.split("\n")
    filtered: list[str] = []
    in_block = False
    for line in lines:
        if line.startswith("Index: "):
            path = line.removeprefix("Index: ").strip()
            in_block = path.startswith(prefix)
        if in_block:
            filtered.append(line)
    return "\n".join(filtered)


def merge_reports(reports: list[dict]) -> dict:
    """Merge multiple CodeMaker JSON reports into one."""
    if len(reports) == 1 and reports[0] is not None:
        return reports[0]

    merged: dict = {
        "summary": "",
        "files": [],
        "risks": [],
        "cross_module_impact": [],
        "recommendation": "确认后发布",
    }

    summaries = []
    for r in reports:
        if r is None:
            continue
        summaries.append(r.get("summary", ""))
        merged["files"].extend(r.get("files", []))
        merged["risks"].extend(r.get("risks", []))
        merged["cross_module_impact"].extend(r.get("cross_module_impact", []))

    merged["summary"] = "; ".join(summaries)

    risks = [r for r in merged["risks"] if r.get("severity") == "high"]
    if risks:
        merged["recommendation"] = "建议人工复核"

    return merged

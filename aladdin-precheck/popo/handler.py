import logging
import json
import re
from popo.command import CheckCommand
from orchestrator.engine import run_check, REPORT_BASE_URL
from orchestrator.confirm import confirm_release
from popo.message_service import MessageService

logger = logging.getLogger(__name__)


async def handle_message(raw_msg: dict, msg_service: MessageService):
    text = raw_msg.get("content", raw_msg.get("text", ""))
    user_id = raw_msg.get("sender_id", raw_msg.get("user_id", ""))
    group_id = raw_msg.get("group_id", "")

    if not text or not group_id:
        return

    cmd = CheckCommand.parse(text)
    if cmd:
        await _handle_check(cmd, user_id, group_id, msg_service)
        return

    if "确认发布" in text:
        await _handle_confirm(text, user_id, group_id, msg_service)
        return

    reply_map = {
        "帮助": "发布检查bot使用说明\n\n@G86程序小助手 检查 <项目> r<目标版本>\n例: 检查 game-server r13500\n\n确认发布 <报告ID>",
        "ping": "pong",
    }
    reply = reply_map.get(text)
    if reply:
        await msg_service.send_summary(group_id, reply)
        return

    await msg_service.send_summary(group_id, f"未识别指令: {text}\n发送「帮助」查看说明")


async def _handle_check(cmd: CheckCommand, user_id: str, group_id: str, svc: MessageService):
    await svc.send_summary(group_id, f"收到检查请求: {cmd.project} r{cmd.target_rev}，正在分析...")

    try:
        record = await run_check(cmd.project, cmd.target_rev, initiator=user_id)
    except ValueError as e:
        await svc.send_summary(group_id, f"检查失败: {e}")
        return

    link = f"{REPORT_BASE_URL}/{record['id']}"
    summary = _build_summary(record, link)
    await svc.send_summary(group_id, summary)


async def _handle_confirm(text: str, user_id: str, group_id: str, svc: MessageService):
    m = re.search(r"确认发布\s*#?(\S+)", text)
    if not m:
        await svc.send_summary(group_id, "请使用格式：确认发布 <报告ID>")
        return

    report_id = m.group(1)
    result = await confirm_release(report_id, user_id, svc, group_id)
    await svc.send_summary(group_id, result)


def _build_summary(record: dict, link: str) -> str:
    servers = json.loads(record.get("affected_servers", "[]"))
    types = json.loads(record.get("change_types", "{}"))

    servers_str = ", ".join(servers) if servers else "(无)"
    types_str = ", ".join(f"{k}({len(v)})" for k, v in types.items()) if types else "(无)"

    return f"""🤖 检查完成 | {record['project']}
─────────────────────────────
基线: r{record['baseline_rev']} → 目标: r{record['target_rev']}
影响服务器: {servers_str}
变更类型: {types_str}

📄 详细报告: {link}

值周人员请确认后回复"确认发布 #{record['id']}\""""

import json
import logging
import httpx
from config.settings import settings

logger = logging.getLogger(__name__)


async def call_codemaker(user_prompt: str) -> dict | None:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.codemaker.auth_token}",
    }
    payload = {
        "model": settings.codemaker.model,
        "messages": [
            {"role": "system", "content": _system_prompt()},
            {"role": "user", "content": user_prompt},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=settings.codemaker.timeout_seconds) as client:
            resp = await client.post(
                "https://api.codemaker.netease.com/v1/chat/completions",
                headers=headers,
                json=payload,
            )
        if resp.status_code != 200:
            logger.error("CodeMaker returned %d: %s", resp.status_code, resp.text[:200])
            return None

        body = resp.json()
        content = body["choices"][0]["message"]["content"]
        return _extract_json(content)

    except httpx.TimeoutException:
        logger.error("CodeMaker timed out (%ds)", settings.codemaker.timeout_seconds)
        return None
    except Exception as e:
        logger.error("CodeMaker call failed: %s", e)
        return None


def _system_prompt() -> str:
    return """你是游戏服务器发布审查助手。根据提交记录和代码变更，输出结构化审查结论。

输出格式为 JSON（不要输出其他内容）：
{
  "summary": "一句话概述本次变更",
  "files": [
    {"path": "变更文件路径", "description": "变更描述", "concerns": ["关注点1"]}
  ],
  "risks": [
    {"severity": "high|medium|low", "files": ["关联文件"], "issue": "风险描述", "suggestion": "建议"}
  ],
  "cross_module_impact": ["跨模块影响说明"],
  "recommendation": "确认后发布 或 建议人工复核"
}

审查原则：
- 关注核心逻辑变更、协议兼容性、数据库变更安全性
- 标记硬编码、缺少错误处理等常见问题
- 跨模块引用需要特别标注"""


def _extract_json(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1])
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        logger.error("CodeMaker returned non-JSON: %s", text[:200])
        return None

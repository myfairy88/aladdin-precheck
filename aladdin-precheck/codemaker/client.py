import json
import logging
import os
import subprocess
import sys
from config.settings import settings

logger = logging.getLogger(__name__)

CODEMAKER_PATH = os.path.join(
    os.path.expanduser("~"), ".codemaker", "bin", "codemaker.exe"
)


async def call_codemaker(user_prompt: str) -> dict | None:
    system = _system_prompt()
    full_prompt = f"{system}\n\n---\n{user_prompt}"

    env = os.environ.copy()
    if settings.codemaker.auth_user:
        env["CODEMAKER_AUTH_USER"] = settings.codemaker.auth_user
    if settings.codemaker.auth_token:
        env["CODEMAKER_AUTH_TOKEN"] = settings.codemaker.auth_token

    logger.info("[CodeMaker] 调用 CLI, model=%s", settings.codemaker.model)

    try:
        if sys.platform == "win32":
            cmd = [CODEMAKER_PATH, "run", full_prompt, "-m", settings.codemaker.model]
        else:
            cmd = ["codemaker", "run", full_prompt, "-m", settings.codemaker.model]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=settings.codemaker.timeout_seconds,
            env=env,
        )

        if result.returncode != 0:
            err = result.stderr.strip() or result.stdout.strip() or "无输出"
            logger.error("CodeMaker CLI failed (code=%d): %s", result.returncode, err[:200])
            return None

        output = (result.stdout or "").strip()
        lines = output.split("\n")
        if len(lines) > 1 and lines[0].startswith(">"):
            output = "\n".join(lines[1:]).strip()

        logger.info("[CodeMaker] Review 生成成功，长度: %d字", len(output))
        return _extract_json(output)

    except subprocess.TimeoutExpired:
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

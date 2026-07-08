import asyncio
import logging

logger = logging.getLogger(__name__)


async def svn_log(svn_url: str, from_rev: int, to_rev: int) -> str:
    cmd = ["svn", "log", "-r", f"{from_rev}:{to_rev}", svn_url]
    return await _run_svn(cmd)


async def svn_diff(svn_url: str, from_rev: int, to_rev: int) -> str:
    cmd = ["svn", "diff", "-r", f"{from_rev}:{to_rev}", svn_url]
    return await _run_svn(cmd)


async def _run_svn(cmd: list[str]) -> str:
    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    if process.returncode != 0:
        err = stderr.decode("utf-8", errors="replace")
        logger.error("SVN command failed: %s", err)
        raise RuntimeError(f"SVN command failed: {err}")
    return stdout.decode("utf-8", errors="replace")

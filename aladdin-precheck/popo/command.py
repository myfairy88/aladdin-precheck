# 指令解析
import re
from dataclasses import dataclass

CMD_PATTERN = re.compile(
    r"@\S+\s+检查\s+(\S+?)\s+(?:(\S+)\s+)?r(\d+)"
)
# @\S+          → @任意非空白（@Bot名字）
# \s+检查\s+    → 空格+检查+空格
# (\S+?)        → 捕获组1: 项目名（非贪婪，最短匹配）
# \s+           → 空格
# (?:(\S+)\s+)? → 非捕获组+可选: 捕获组2为检查类型，如 sql/code/hotfix
# r(\d+)        → r开头+捕获组3: 数字版本号

@dataclass
class CheckCommand:
    project: str
    target_rev: int
    check_type: str | None = None

    @classmethod
    def parse(cls, text: str) -> "CheckCommand | None":
        m = CMD_PATTERN.search(text)
        if not m:
            return None
        project = m.group(1)
        check_type = m.group(2)
        target_rev = int(m.group(3))
        return cls(project=project, target_rev=target_rev, check_type=check_type)

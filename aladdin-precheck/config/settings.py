from pydantic import BaseModel
from pathlib import Path
import yaml


class POPOConfig(BaseModel):
    app_key: str = ""
    app_secret: str = ""
    aes_key: str = ""
    bot_name: str = "G86程序小助手"


class CodeMakerConfig(BaseModel):
    model: str = "netease-codemaker/deepseek-v4-flash"
    auth_user: str = ""
    auth_token: str = ""
    timeout_seconds: int = 300


class ProjectConfig(BaseModel):
    svn_url: str = ""
    change_types: dict = {}
    server_mapping: dict = {}
    on_duty: list[str] = []


class AladdinConfig(BaseModel):
    api_url: str = ""
    token: str = ""


class Settings(BaseModel):
    popo: POPOConfig = POPOConfig()
    codemaker: CodeMakerConfig = CodeMakerConfig()
    aladdin: AladdinConfig = AladdinConfig()
    projects: dict[str, ProjectConfig] = {}
    db_path: str = "data/precheck.db"
    diff_split_threshold: int = 5000


def load_config(path: str = "config.yaml") -> Settings:
    raw = {}
    if Path(path).exists():
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
    return Settings(**raw)


settings = load_config()

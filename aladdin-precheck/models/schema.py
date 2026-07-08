from sqlalchemy import create_engine, Column, String, Integer, Text, DateTime
from sqlalchemy.orm import DeclarativeBase, Session
from datetime import datetime, timezone
from pathlib import Path
from config.settings import settings


class Base(DeclarativeBase):
    pass


class CheckRecord(Base):
    __tablename__ = "check_records"

    id = Column(String, primary_key=True)
    project = Column(String, nullable=False)
    baseline_rev = Column(Integer, nullable=False)
    target_rev = Column(Integer, nullable=False)
    diff_text = Column(Text)
    svn_log = Column(Text)
    change_types = Column(Text)
    affected_servers = Column(Text)
    codemaker_report = Column(Text)
    status = Column(String, default="checking")
    initiator = Column(String)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class DeploymentLog(Base):
    __tablename__ = "deployment_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project = Column(String, nullable=False)
    baseline_rev = Column(Integer, nullable=False)
    target_rev = Column(Integer, nullable=False)
    deployed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


engine = create_engine(f"sqlite:///{settings.db_path}", connect_args={"check_same_thread": False})


def init_db():
    db_file = Path(settings.db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)

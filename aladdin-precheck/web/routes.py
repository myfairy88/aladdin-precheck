import json
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from models.schema import CheckRecord, engine
from pathlib import Path

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
templates.env.filters["from_json"] = lambda s: json.loads(s) if isinstance(s, str) and s.strip() else s


@router.get("/report/{report_id}", response_class=HTMLResponse)
async def view_report(request: Request, report_id: str):
    with Session(engine) as session:
        record = session.get(CheckRecord, report_id)
        if not record:
            return HTMLResponse("<h1>404 - 报告不存在</h1>", status_code=404)

        change_types = _safe_json(record.change_types)
        affected_servers = _safe_json(record.affected_servers)

        return templates.TemplateResponse("report.html", {
            "request": request,
            "record": record,
            "change_types": change_types,
            "affected_servers": affected_servers,
        })


def _safe_json(raw):
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return raw
    return raw

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from models.schema import CheckRecord, engine
from pathlib import Path

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


@router.get("/report/{report_id}", response_class=HTMLResponse)
async def view_report(request: Request, report_id: str):
    with Session(engine) as session:
        record = session.get(CheckRecord, report_id)
        if not record:
            return HTMLResponse("<h1>404 - 报告不存在</h1>", status_code=404)

        return templates.TemplateResponse("report.html", {
            "request": request,
            "record": record,
        })

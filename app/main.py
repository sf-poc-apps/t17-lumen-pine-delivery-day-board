import datetime as dt
import os
import pathlib

from fastapi import FastAPI, Form, Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import weather
from app.store import make_store

BASE = pathlib.Path(__file__).parent
app = FastAPI(title="Lumen & Pine Delivery-Day Board")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")
templates.env.globals["sf"] = {"expires": os.environ.get("SF_EXPIRES", ""), "env": os.environ.get("SF_ENV", "local")}
store = make_store()

MAX_AREA_LEN = 100
MAX_NOTE_LEN = 500
MAX_DATE_LEN = 10
COLLECTION = "deliveries"


def _render_board(request: Request, error: str = "", form: dict | None = None):
    deliveries = sorted(
        store.list(COLLECTION),
        key=lambda d: (d.get("date", ""), d.get("created_at", "")),
    )
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "deliveries": deliveries,
            "weather": weather.get_weather(),
            "error": error,
            "form": form or {},
        },
    )


@app.get("/healthz", response_class=PlainTextResponse)
def healthz():
    return "ok"


@app.get("/")
def index(request: Request):
    return _render_board(request)


@app.post("/deliveries")
def create_delivery(
    request: Request,
    date: str = Form("", max_length=MAX_DATE_LEN),
    area: str = Form("", max_length=MAX_AREA_LEN),
    note: str = Form("", max_length=MAX_NOTE_LEN),
):
    date = date.strip()
    area = area.strip()
    note = note.strip()
    try:
        dt.date.fromisoformat(date)
    except ValueError:
        return _render_board(request, "Please enter a valid date (YYYY-MM-DD).", {"date": date, "area": area, "note": note})
    if not area:
        return _render_board(request, "Please enter an area.", {"date": date, "area": area, "note": note})
    store.create(COLLECTION, {"date": date, "area": area[:MAX_AREA_LEN], "note": note[:MAX_NOTE_LEN]})
    return RedirectResponse("/", status_code=303)


@app.post("/deliveries/{delivery_id}/delete")
def delete_delivery(delivery_id: str):
    store.delete(COLLECTION, delivery_id)
    return RedirectResponse("/", status_code=303)
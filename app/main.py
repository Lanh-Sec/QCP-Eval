from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.tls_info import Connection, describe

BASE = Path(__file__).parent

# The interactive API docs load scripts from a CDN, which the CSP below blocks.
app = FastAPI(title="QCP-Eval", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'self'; img-src 'self'; "
        "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if not request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"  # each response describes one connection
    return response


def connection_for(request: Request) -> Connection:
    # nginx overwrites these headers on every request, so a browser can't set them.
    # That only holds while nginx is the sole route in: compose.yaml publishes the
    # app on 127.0.0.1 for this reason.
    headers = request.headers
    return describe(
        protocol=headers.get("x-tls-protocol"),
        cipher=headers.get("x-tls-cipher"),
        group=headers.get("x-tls-group"),
    )


@app.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {"conn": connection_for(request)})


@app.api_route("/api/connection", methods=["GET", "HEAD"])
def connection(request: Request):
    return JSONResponse(connection_for(request).as_dict())


@app.api_route("/healthz", methods=["GET", "HEAD"])
def healthz():
    return {"status": "ok"}

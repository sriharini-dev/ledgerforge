from pathlib import Path
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

ui_router = APIRouter(tags=["Frontend UI"])

TEMPLATE_FILE_PATH = Path(__file__).resolve().parent.parent / "templates" / "index.html"

def load_template_content() -> str:
    if TEMPLATE_FILE_PATH.exists():
        return TEMPLATE_FILE_PATH.read_text(encoding="utf-8")
    return "<html><body><h1>LedgerForge Cloud Portal</h1></body></html>"

@ui_router.get("/", response_class=HTMLResponse)
@ui_router.get("/ui", response_class=HTMLResponse)
def get_user_interface():
    html_content = load_template_content()
    return HTMLResponse(content=html_content, status_code=200)

"""pages.py — HTML-сторінки: інтерфейс пристрою та обидва пристрої поруч."""

from fastapi import APIRouter
from fastapi.responses import FileResponse, HTMLResponse

from server.config import STATIC_DIR, UI_URL_A, UI_URL_B

router = APIRouter(include_in_schema=False)


@router.get("/")
def index_page():
    return FileResponse(STATIC_DIR / "index.html")


@router.get("/dual")
def dual_page():
    """Обидва пристрої поруч на одному екрані (дві незалежні сторінки)."""
    html = (STATIC_DIR / "dual.html").read_text(encoding="utf-8")
    return HTMLResponse(html.replace("{{URL_A}}", UI_URL_A).replace("{{URL_B}}", UI_URL_B))

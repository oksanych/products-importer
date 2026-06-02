from __future__ import annotations

import logging
import secrets
import shutil
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.background import BackgroundTask

from src.app_service import AppServiceError, generate_from_user_input, generate_search_queries_for_user_input
from src.prom_contract import (
    MAX_SEARCH_QUERIES_LENGTH,
    MAX_SEARCH_QUERY_WORD_LENGTH,
    POSITION_TITLE_INPUT_MAX_LENGTH,
    POSITION_TITLE_UKR_INPUT_MAX_LENGTH,
)
from src.settings import AppSettings, load_settings


BASE_DIR = Path(__file__).resolve().parent
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

logger = logging.getLogger(__name__)
security = HTTPBasic(auto_error=False)
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def create_app(settings: AppSettings | None = None) -> FastAPI:
    app_settings = settings or load_settings()
    app_settings.validate()

    app = FastAPI(
        title="Product Importer UI",
        docs_url=None if app_settings.is_production else "/docs",
        redoc_url=None if app_settings.is_production else "/redoc",
        openapi_url=None if app_settings.is_production else "/openapi.json",
    )
    app.state.settings = app_settings
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request, _auth: None = Depends(require_auth)):
        return _render_form(request)

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon():
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.get("/healthz", include_in_schema=False)
    def healthz():
        return {"ok": True}

    @app.post("/generate")
    def generate(
        request: Request,
        _auth: None = Depends(require_auth),
        product_url: str = Form(...),
        color_id: str = Form(...),
        import_price: str = Form(...),
        position_title: str = Form(...),
        position_title_ukr: str = Form(...),
        search_queries_uk: str = Form("[]"),
        search_queries_ru: str = Form("[]"),
    ):
        try:
            generated = generate_from_user_input(
                product_url,
                color_id,
                import_price,
                position_title,
                position_title_ukr,
                search_queries_uk_raw=search_queries_uk,
                search_queries_ru_raw=search_queries_ru,
                output_root=app_settings.output_root,
                template_path=app_settings.template_path,
            )
        except AppServiceError as error:
            if request.headers.get("x-requested-with") == "fetch":
                return JSONResponse(
                    {"error": error.user_message},
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            return _render_form(
                request,
                error=error.user_message,
                product_url=product_url,
                color_id=color_id,
                import_price=import_price,
                position_title=position_title,
                position_title_ukr=position_title_ukr,
                search_queries_uk=search_queries_uk,
                search_queries_ru=search_queries_ru,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        background = None
        if app_settings.cleanup_downloads and generated.cleanup_dir:
            background = BackgroundTask(
                safe_cleanup_dir,
                generated.cleanup_dir,
                app_settings.output_root,
            )

        return FileResponse(
            path=generated.path,
            filename=generated.filename,
            media_type=XLSX_MEDIA_TYPE,
            background=background,
        )

    @app.post("/search-queries/generate")
    def generate_search_queries(
        _auth: None = Depends(require_auth),
        product_url: str = Form(...),
    ):
        try:
            return JSONResponse(generate_search_queries_for_user_input(product_url))
        except AppServiceError as error:
            return JSONResponse(
                {"error": error.user_message},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

    return app


def require_auth(
    request: Request,
    credentials: Optional[HTTPBasicCredentials] = Depends(security),
) -> None:
    settings: AppSettings = request.app.state.settings
    if not settings.auth_enabled:
        return

    if credentials is None:
        raise _auth_error()

    username_matches = _constant_time_equal(credentials.username, settings.username or "")
    password_matches = _constant_time_equal(credentials.password, settings.password or "")
    if not (username_matches and password_matches):
        raise _auth_error()


def safe_cleanup_dir(dir_path: Path, output_root: Path) -> None:
    try:
        resolved_dir = dir_path.resolve()
        resolved_root = output_root.resolve()

        if resolved_dir == resolved_root:
            logger.warning("Refusing to delete output root: %s", resolved_root)
            return

        if resolved_root not in resolved_dir.parents:
            logger.warning("Refusing to delete path outside output root: %s", resolved_dir)
            return

        if not resolved_dir.is_dir():
            logger.warning("Cleanup path is not a directory: %s", resolved_dir)
            return

        shutil.rmtree(resolved_dir)
    except Exception:
        logger.exception("Failed to cleanup generated file directory: %s", dir_path)


def _constant_time_equal(left: str, right: str) -> bool:
    return secrets.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def _auth_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        headers={"WWW-Authenticate": "Basic"},
    )


def _render_form(
    request: Request,
    *,
    error: str | None = None,
    product_url: str = "",
    color_id: str = "",
    import_price: str = "",
    position_title: str = "",
    position_title_ukr: str = "",
    search_queries_uk: str = "[]",
    search_queries_ru: str = "[]",
    status_code: int = status.HTTP_200_OK,
):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "request": request,
            "error": error,
            "product_url": product_url,
            "color_id": color_id,
            "import_price": import_price,
            "position_title": position_title,
            "position_title_ukr": position_title_ukr,
            "search_queries_uk": search_queries_uk,
            "search_queries_ru": search_queries_ru,
            "position_title_maxlength": POSITION_TITLE_INPUT_MAX_LENGTH,
            "position_title_ukr_maxlength": POSITION_TITLE_UKR_INPUT_MAX_LENGTH,
            "max_search_queries_length": MAX_SEARCH_QUERIES_LENGTH,
            "max_search_query_word_length": MAX_SEARCH_QUERY_WORD_LENGTH,
        },
        status_code=status_code,
    )


app = create_app()

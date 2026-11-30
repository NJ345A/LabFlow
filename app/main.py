import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from . import models  # noqa: F401 (importing registers the tables)
from .database import Base, SessionLocal, engine
from .dependencies import LoginRequired
from .exceptions import (BusinessRuleError, InvalidTransitionError,
                         NotFoundError, PermissionDeniedError)
from .routers import audit, auth, pages, patients, samples, tests
from .seed import seed_users
from .templating import BASE_DIR

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_users(db)
    yield


app = FastAPI(
    title="LabFlow LIMS",
    description="DEMONSTRATION SYSTEM with fictional data. Not a clinically validated product.",
    lifespan=lifespan,
)
app.add_middleware(SessionMiddleware,
                   secret_key=os.getenv("SECRET_KEY", "dev-only-change-me"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(samples.router)
app.include_router(tests.router)
app.include_router(audit.router)
app.include_router(pages.router)


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/ui/dashboard", status_code=303)


@app.exception_handler(LoginRequired)
async def login_required_handler(request: Request, exc: LoginRequired):
    return RedirectResponse("/ui/login", status_code=303)


_ERROR_STATUS = {
    NotFoundError: 404,
    InvalidTransitionError: 409,
    BusinessRuleError: 422,
    PermissionDeniedError: 403,
}


def _make_handler(code: int):
    async def handler(request: Request, exc: Exception):
        return JSONResponse(status_code=code, content={"detail": str(exc)})
    return handler


for exc_type, code in _ERROR_STATUS.items():
    app.add_exception_handler(exc_type, _make_handler(code))
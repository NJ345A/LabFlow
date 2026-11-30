import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from . import models  # noqa: F401
from .database import Base, engine
from .exceptions import (BusinessRuleError, InvalidTransitionError,
                         NotFoundError, PermissionDeniedError)
from .routers import patients

logging.basicConfig(level=logging.INFO)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="LabFlow LIMS",
    description="DEMONSTRATION SYSTEM with fictional data. Not a clinically validated product.",
)
app.include_router(patients.router)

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
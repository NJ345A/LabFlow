from pathlib import Path
from fastapi import Request
from fastapi.templating import Jinja2Templates
from .constants import PERMISSIONS, Role

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def can(user, permission: str) -> bool:
    return Role(user.role) in PERMISSIONS[permission]


templates.env.globals["can"] = can  # usable inside templates


def flash(request: Request, message: str, kind: str = "success") -> None:
    flashes = list(request.session.get("_flashes", []))
    flashes.append({"msg": message, "kind": kind})
    request.session["_flashes"] = flashes


def render(request: Request, name: str, user=None, **context):
    flashes = request.session.pop("_flashes", [])
    return templates.TemplateResponse(
        request, name, {"user": user, "flashes": flashes, **context}
    )
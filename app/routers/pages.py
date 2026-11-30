from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..dependencies import page_user
from ..models import User
from ..security import verify_password
from ..services.audit_service import list_audit_logs, record_audit
from ..services.dashboard_service import get_stats
from ..services.sample_service import SampleService
from ..templating import can, flash, render

router = APIRouter(prefix="/ui", include_in_schema=False)


def redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)


@router.get("/login")
def login_page(request: Request):
    return render(request, "login.html")


@router.post("/login")
def login_submit(request: Request, username: str = Form(...), password: str = Form(...),
                 db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == username))
    if user is None or not verify_password(password, user.password_hash):
        flash(request, "Invalid username or password", "error")
        return redirect("/ui/login")
    request.session["user_id"] = user.id
    record_audit(db, user.id, "LOGIN", "user", user.id)
    db.commit()
    return redirect("/ui/dashboard")


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return redirect("/ui/login")


@router.get("/dashboard")
def dashboard(request: Request, db: Session = Depends(get_db),
              user: User = Depends(page_user)):
    usernames = {u.id: u.username for u in db.scalars(select(User))}
    recent_audit = list_audit_logs(db, 8) if can(user, "view_audit") else None
    recent_samples = list(reversed(SampleService(db).list_samples()))[:8]
    return render(request, "dashboard.html", user, stats=get_stats(db),
                  recent_audit=recent_audit, recent_samples=recent_samples,
                  usernames=usernames)
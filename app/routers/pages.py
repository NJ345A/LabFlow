from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..constants import Role, SampleStatus
from ..database import get_db
from ..dependencies import page_user
from ..exceptions import LabFlowError, PermissionDeniedError
from ..models import User
from ..schemas import PatientCreate, ResultIn, SampleCreate, TestCreate
from ..security import verify_password
from ..services.audit_service import list_audit_logs, record_audit
from ..services.dashboard_service import get_stats
from ..services.patient_service import PatientService
from ..services.sample_service import VALID_TRANSITIONS, SampleService
from ..services.test_service import LabTestService
from ..templating import can, flash, render

router = APIRouter(prefix="/ui", include_in_schema=False)


def redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)


def check(user: User, permission: str) -> None:
    if not can(user, permission):
        raise PermissionDeniedError(f"Your role is not allowed to {permission.replace('_', ' ')}")


def run(request: Request, back_url: str, action) -> RedirectResponse:
    """Run a form action; turn success/failure into a flash message."""
    try:
        flash(request, action(), "success")
    except ValidationError as e:
        details = "; ".join(f"{err['loc'][-1] if err['loc'] else 'input'}: {err['msg']}"
                            for err in e.errors())
        flash(request, f"Invalid input - {details}", "error")
    except (LabFlowError, ValueError) as e:
        flash(request, str(e), "error")
    return redirect(back_url)


# ---------- auth ----------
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


# ---------- dashboard ----------
@router.get("/dashboard")
def dashboard(request: Request, db: Session = Depends(get_db), user: User = Depends(page_user)):
    usernames = {u.id: u.username for u in db.scalars(select(User))}
    recent_audit = list_audit_logs(db, 8) if can(user, "view_audit") else None
    recent_samples = list(reversed(SampleService(db).list_samples()))[:8]
    return render(request, "dashboard.html", user, stats=get_stats(db),
                  recent_audit=recent_audit, recent_samples=recent_samples,
                  usernames=usernames)


# ---------- patients ----------
@router.get("/patients")
def patients_page(request: Request, search: str = "", db: Session = Depends(get_db),
                  user: User = Depends(page_user)):
    patients = PatientService(db).search(search.strip() or None)
    return render(request, "patients.html", user, patients=patients, search=search)


@router.post("/patients")
def patients_create(request: Request, name: str = Form(""), age: str = Form(""),
                    gender: str = Form(""), contact: str = Form(""),
                    db: Session = Depends(get_db), user: User = Depends(page_user)):
    def action():
        check(user, "register_patient")
        data = PatientCreate(name=name.strip(), age=age, gender=gender,
                             contact=contact.strip() or None)
        p = PatientService(db).register_patient(user.id, data)
        return f"Patient {p.patient_code} registered"
    return run(request, "/ui/patients", action)


@router.get("/patients/{patient_id}")
def patient_detail(patient_id: int, request: Request, db: Session = Depends(get_db),
                   user: User = Depends(page_user)):
    patient = PatientService(db).get_patient(patient_id)
    return render(request, "patient_detail.html", user, patient=patient)


# ---------- samples ----------
@router.get("/samples")
def samples_page(request: Request, status: str = "", db: Session = Depends(get_db),
                 user: User = Depends(page_user)):
    valid = {s.value for s in SampleStatus}
    status_filter = SampleStatus(status) if status in valid else None
    return render(request, "samples.html", user,
                  samples=SampleService(db).list_samples(status_filter),
                  patients=PatientService(db).search(None),
                  statuses=[s.value for s in SampleStatus], selected=status)


@router.post("/samples")
def samples_create(request: Request, patient_id: str = Form(""), sample_type: str = Form(""),
                   db: Session = Depends(get_db), user: User = Depends(page_user)):
    def action():
        check(user, "register_sample")
        data = SampleCreate(patient_id=patient_id, sample_type=sample_type)
        s = SampleService(db).register_sample(user.id, data.patient_id, data.sample_type)
        return f"Sample {s.sample_code} registered"
    return run(request, "/ui/samples", action)


@router.get("/samples/{sample_id}")
def sample_detail(sample_id: int, request: Request, db: Session = Depends(get_db),
                  user: User = Depends(page_user)):
    sample = SampleService(db).get_sample(sample_id)
    current = SampleStatus(sample.status)
    options = []
    for nxt in VALID_TRANSITIONS[current]:
        reviewer_step = nxt == SampleStatus.COMPLETED
        if reviewer_step == (user.role == Role.REVIEWER.value):
            options.append(nxt.value)
    all_states = [s.value for s in SampleStatus]
    return render(request, "sample_detail.html", user, sample=sample, options=options,
                  all_states=all_states, current_index=all_states.index(current.value))


@router.post("/samples/{sample_id}/status")
def sample_status(sample_id: int, request: Request, status: str = Form(""),
                  db: Session = Depends(get_db), user: User = Depends(page_user)):
    def action():
        check(user, "update_sample_status")
        s = SampleService(db).update_status(user, sample_id, SampleStatus(status))
        return f"Sample moved to {s.status}"
    return run(request, f"/ui/samples/{sample_id}", action)


@router.post("/samples/{sample_id}/tests")
def sample_add_test(sample_id: int, request: Request, test_name: str = Form(""),
                    unit: str = Form(""), reference_range: str = Form(""),
                    db: Session = Depends(get_db), user: User = Depends(page_user)):
    def action():
        check(user, "create_test")
        data = TestCreate(sample_id=sample_id, test_name=test_name.strip(),
                          unit=unit.strip() or None,
                          reference_range=reference_range.strip() or None)
        t = LabTestService(db).create_test(user.id, data)
        return f"Test '{t.test_name}' assigned"
    return run(request, f"/ui/samples/{sample_id}", action)


# ---------- tests ----------
@router.post("/tests/{test_id}/result")
def test_result(test_id: int, request: Request, result: str = Form(""),
                db: Session = Depends(get_db), user: User = Depends(page_user)):
    sample_id = LabTestService(db).get_test(test_id).sample_id

    def action():
        check(user, "enter_result")
        data = ResultIn(result=result)
        LabTestService(db).enter_result(user.id, test_id, data.result)
        return "Result saved"
    return run(request, f"/ui/samples/{sample_id}", action)


@router.post("/tests/{test_id}/approve")
def test_approve(test_id: int, request: Request, db: Session = Depends(get_db),
                 user: User = Depends(page_user)):
    sample_id = LabTestService(db).get_test(test_id).sample_id

    def action():
        check(user, "approve_result")
        LabTestService(db).approve_result(user.id, test_id)
        return "Result approved"
    return run(request, f"/ui/samples/{sample_id}", action)


# ---------- audit ----------
@router.get("/audit")
def audit_page(request: Request, db: Session = Depends(get_db), user: User = Depends(page_user)):
    if not can(user, "view_audit"):
        flash(request, "Your role cannot view the audit log", "error")
        return redirect("/ui/dashboard")
    usernames = {u.id: u.username for u in db.scalars(select(User))}
    return render(request, "audit.html", user, logs=list_audit_logs(db, 200), usernames=usernames)
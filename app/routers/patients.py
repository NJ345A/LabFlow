from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..dependencies import require_permission
from ..models import User
from ..schemas import PatientCreate, PatientOut
from ..services.patient_service import PatientService

router = APIRouter(prefix="/patients", tags=["patients"])


@router.post("/", response_model=PatientOut, status_code=201)
def create_patient(data: PatientCreate, db: Session = Depends(get_db),
                   user: User = Depends(require_permission("register_patient"))):
    return PatientService(db).register_patient(user.id, data)


@router.get("/", response_model=list[PatientOut])
def list_patients(search: str | None = None, db: Session = Depends(get_db),
                  _: User = Depends(require_permission("view_patients"))):
    return PatientService(db).search(search)


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db),
                _: User = Depends(require_permission("view_patients"))):
    return PatientService(db).get_patient(patient_id)
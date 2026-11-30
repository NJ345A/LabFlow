from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas import PatientCreate, PatientOut
from ..services.patient_service import PatientService

router = APIRouter(prefix="/patients", tags=["patients"])


@router.post("/", response_model=PatientOut, status_code=201)
def create_patient(data: PatientCreate, db: Session = Depends(get_db)):
    return PatientService(db).register_patient(None, data)


@router.get("/", response_model=list[PatientOut])
def list_patients(search: str | None = None, db: Session = Depends(get_db)):
    return PatientService(db).search(search)


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    return PatientService(db).get_patient(patient_id)
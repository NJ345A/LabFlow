from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from ..exceptions import NotFoundError
from ..models import Patient
from ..schemas import PatientCreate
from .audit_service import record_audit


class PatientService:
    def __init__(self, db: Session):
        self.db = db

    def register_patient(self, user_id: int | None, data: PatientCreate) -> Patient:
        try:
            patient = Patient(**data.model_dump())
            self.db.add(patient)
            self.db.flush()
            patient.patient_code = f"PAT-{patient.id:05d}"
            record_audit(self.db, user_id, "REGISTER_PATIENT", "patient",
                         patient.id, new_value=patient.patient_code)
            self.db.commit()
        except Exception:
            self.db.rollback()  # undo everything if any step fails
            raise
        return patient

    def get_patient(self, patient_id: int) -> Patient:
        patient = self.db.get(Patient, patient_id)
        if patient is None:
            raise NotFoundError(f"Patient {patient_id} not found")
        return patient

    def search(self, query: str | None = None) -> list[Patient]:
        stmt = select(Patient).order_by(Patient.id)
        if query:
            like = f"%{query}%"
            stmt = stmt.where(or_(Patient.name.ilike(like), Patient.patient_code.ilike(like)))
        return list(self.db.scalars(stmt))
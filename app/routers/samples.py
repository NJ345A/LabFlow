from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..constants import SampleStatus
from ..database import get_db
from ..dependencies import require_permission
from ..models import User
from ..schemas import SampleCreate, SampleOut, StatusUpdate
from ..services.sample_service import SampleService

router = APIRouter(prefix="/samples", tags=["samples"])


@router.post("/", response_model=SampleOut, status_code=201)
def create_sample(data: SampleCreate, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("register_sample"))):
    return SampleService(db).register_sample(user.id, data.patient_id, data.sample_type)


@router.get("/", response_model=list[SampleOut])
def list_samples(status: SampleStatus | None = None, db: Session = Depends(get_db),
                 _: User = Depends(require_permission("view_patients"))):
    return SampleService(db).list_samples(status)


@router.get("/{sample_id}", response_model=SampleOut)
def get_sample(sample_id: int, db: Session = Depends(get_db),
               _: User = Depends(require_permission("view_patients"))):
    return SampleService(db).get_sample(sample_id)


@router.patch("/{sample_id}/status", response_model=SampleOut)
def update_status(sample_id: int, data: StatusUpdate, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("update_sample_status"))):
    return SampleService(db).update_status(user.id, sample_id, data.status)
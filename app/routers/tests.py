from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..dependencies import require_permission
from ..models import User
from ..schemas import ResultIn, TestCreate, TestOut
from ..services.test_service import LabTestService

router = APIRouter(prefix="/tests", tags=["tests"])


@router.post("/", response_model=TestOut, status_code=201)
def create_test(data: TestCreate, db: Session = Depends(get_db),
                user: User = Depends(require_permission("create_test"))):
    return LabTestService(db).create_test(user.id, data)


@router.get("/{test_id}", response_model=TestOut)
def get_test(test_id: int, db: Session = Depends(get_db),
             _: User = Depends(require_permission("view_patients"))):
    return LabTestService(db).get_test(test_id)


@router.patch("/{test_id}/result", response_model=TestOut)
def enter_result(test_id: int, data: ResultIn, db: Session = Depends(get_db),
                 user: User = Depends(require_permission("enter_result"))):
    return LabTestService(db).enter_result(user.id, test_id, data.result)


@router.patch("/{test_id}/approve", response_model=TestOut)
def approve_result(test_id: int, db: Session = Depends(get_db),
                   user: User = Depends(require_permission("approve_result"))):
    return LabTestService(db).approve_result(user.id, test_id)
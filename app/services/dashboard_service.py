from sqlalchemy import func, select
from sqlalchemy.orm import Session
from ..constants import SampleStatus, TestStatus
from ..models import LabTest, Patient, Sample


def get_stats(db: Session) -> dict:
    by_status = dict(db.execute(
        select(Sample.status, func.count(Sample.id)).group_by(Sample.status)
    ).all())

    def count_tests(status: TestStatus) -> int:
        return db.scalar(select(func.count(LabTest.id)).where(LabTest.status == status.value)) or 0

    return {
        "total_patients": db.scalar(select(func.count(Patient.id))) or 0,
        "total_samples": db.scalar(select(func.count(Sample.id))) or 0,
        "in_progress": by_status.get(SampleStatus.PROCESSING.value, 0)
                       + by_status.get(SampleStatus.TESTING.value, 0),
        "awaiting_verification": count_tests(TestStatus.RESULT_ENTERED),
        "completed_tests": count_tests(TestStatus.APPROVED),
    }
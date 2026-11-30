from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..constants import Role, SampleStatus, TestStatus
from ..exceptions import (BusinessRuleError, InvalidTransitionError,
                          NotFoundError, PermissionDeniedError)
from ..models import Patient, Sample, User
from .audit_service import record_audit

# The state machine: current state -> states it may move to
VALID_TRANSITIONS: dict[SampleStatus, list[SampleStatus]] = {
    SampleStatus.REGISTERED: [SampleStatus.PROCESSING],
    SampleStatus.PROCESSING: [SampleStatus.TESTING],
    SampleStatus.TESTING: [SampleStatus.PENDING_REVIEW],
    SampleStatus.PENDING_REVIEW: [SampleStatus.COMPLETED],
    SampleStatus.COMPLETED: [],  # final state
}


def is_valid_transition(current: SampleStatus | str, new: SampleStatus | str) -> bool:
    return SampleStatus(new) in VALID_TRANSITIONS[SampleStatus(current)]


class SampleService:
    def __init__(self, db: Session):
        self.db = db

    def register_sample(self, user_id: int | None, patient_id: int, sample_type: str) -> Sample:
        if self.db.get(Patient, patient_id) is None:
            raise NotFoundError(f"Patient {patient_id} not found")
        try:
            sample = Sample(patient_id=patient_id, sample_type=sample_type)
            self.db.add(sample)
            self.db.flush()
            today = datetime.now(timezone.utc).strftime("%Y%m%d")
            sample.sample_code = f"SMP-{today}-{sample.id:04d}"
            record_audit(self.db, user_id, "REGISTER_SAMPLE", "sample",
                         sample.id, new_value=sample.sample_code)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return sample

    def get_sample(self, sample_id: int) -> Sample:
        sample = self.db.get(Sample, sample_id)
        if sample is None:
            raise NotFoundError(f"Sample {sample_id} not found")
        return sample

    def list_samples(self, status: SampleStatus | None = None) -> list[Sample]:
        stmt = select(Sample).order_by(Sample.id)
        if status:
            stmt = stmt.where(Sample.status == status.value)
        return list(self.db.scalars(stmt))

    def update_status(self, user: User, sample_id: int, new_status: SampleStatus) -> Sample:
        sample = self.get_sample(sample_id)
        old = sample.status

        if not is_valid_transition(old, new_status):
            raise InvalidTransitionError(f"Cannot move sample from {old} to {new_status.value}")

        # Business rules for specific transitions
        if new_status == SampleStatus.PENDING_REVIEW:
            if not sample.tests or any(t.result is None for t in sample.tests):
                raise BusinessRuleError("All tests need a result before submitting for review")
        if new_status == SampleStatus.COMPLETED:
            if user.role != Role.REVIEWER.value:
                raise PermissionDeniedError("Only a reviewer can complete a sample")
            if any(t.status != TestStatus.APPROVED.value for t in sample.tests):
                raise BusinessRuleError("All tests must be approved before completing")
        elif user.role == Role.REVIEWER.value:
            raise PermissionDeniedError("Reviewers can only complete samples")

        try:
            sample.status = new_status.value
            record_audit(self.db, user.id, "UPDATE_SAMPLE_STATUS", "sample",
                         sample.id, old_value=old, new_value=new_status.value)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return sample
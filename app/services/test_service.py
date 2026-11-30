from sqlalchemy.orm import Session
from ..constants import SampleStatus, TestStatus
from ..exceptions import BusinessRuleError, NotFoundError
from ..models import LabTest, Sample
from ..schemas import TestCreate
from .audit_service import record_audit


class LabTestService:
    __test__ = False  # keeps pytest from collecting this class

    def __init__(self, db: Session):
        self.db = db

    def get_test(self, test_id: int) -> LabTest:
        test = self.db.get(LabTest, test_id)
        if test is None:
            raise NotFoundError(f"Test {test_id} not found")
        return test

    def create_test(self, user_id: int, data: TestCreate) -> LabTest:
        sample = self.db.get(Sample, data.sample_id)
        if sample is None:
            raise NotFoundError(f"Sample {data.sample_id} not found")
        if sample.status in (SampleStatus.PENDING_REVIEW.value, SampleStatus.COMPLETED.value):
            raise BusinessRuleError("Cannot add tests to a sample under review or completed")
        try:
            test = LabTest(**data.model_dump())
            self.db.add(test)
            self.db.flush()
            record_audit(self.db, user_id, "CREATE_TEST", "test", test.id,
                         new_value=test.test_name)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return test

    def enter_result(self, user_id: int, test_id: int, result: float) -> LabTest:
        test = self.get_test(test_id)
        if test.sample.status != SampleStatus.TESTING.value:
            raise BusinessRuleError("Results can only be entered while the sample is in TESTING")
        old = test.result
        try:
            test.result = result
            test.status = TestStatus.RESULT_ENTERED.value
            test.entered_by_id = user_id
            record_audit(self.db, user_id, "ENTER_RESULT", "test", test.id,
                         old_value=None if old is None else str(old), new_value=str(result))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return test

    def approve_result(self, user_id: int, test_id: int) -> LabTest:
        test = self.get_test(test_id)
        if test.sample.status != SampleStatus.PENDING_REVIEW.value:
            raise BusinessRuleError("Results can only be approved while the sample is PENDING_REVIEW")
        if test.status != TestStatus.RESULT_ENTERED.value:
            raise BusinessRuleError("Test has no result awaiting approval")
        try:
            test.status = TestStatus.APPROVED.value
            test.approved_by_id = user_id
            record_audit(self.db, user_id, "APPROVE_RESULT", "test", test.id,
                         old_value=TestStatus.RESULT_ENTERED.value,
                         new_value=TestStatus.APPROVED.value)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return test
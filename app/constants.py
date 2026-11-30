from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    TECHNICIAN = "technician"
    REVIEWER = "reviewer"


class SampleStatus(str, Enum):
    REGISTERED = "REGISTERED"
    PROCESSING = "PROCESSING"
    TESTING = "TESTING"
    PENDING_REVIEW = "PENDING_REVIEW"
    COMPLETED = "COMPLETED"


class TestStatus(str, Enum):
    __test__ = False  # stops pytest from mistaking this class for a test
    PENDING = "PENDING"
    RESULT_ENTERED = "RESULT_ENTERED"
    APPROVED = "APPROVED"

    
PERMISSIONS: dict[str, set[Role]] = {
    "register_patient": {Role.ADMIN, Role.TECHNICIAN},
    "view_patients": {Role.ADMIN, Role.TECHNICIAN, Role.REVIEWER},
    "register_sample": {Role.ADMIN, Role.TECHNICIAN},
    "update_sample_status": {Role.ADMIN, Role.TECHNICIAN, Role.REVIEWER},
    "create_test": {Role.ADMIN, Role.TECHNICIAN},
    "enter_result": {Role.TECHNICIAN},
    "approve_result": {Role.REVIEWER},
    "view_audit": {Role.ADMIN, Role.REVIEWER},
}
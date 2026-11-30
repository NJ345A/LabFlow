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
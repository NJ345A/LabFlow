import pytest
from app.constants import SampleStatus
from app.services.sample_service import VALID_TRANSITIONS, is_valid_transition


@pytest.mark.parametrize("current,new", [
    ("REGISTERED", "PROCESSING"),
    ("PROCESSING", "TESTING"),
    ("TESTING", "PENDING_REVIEW"),
    ("PENDING_REVIEW", "COMPLETED"),
])
def test_valid_transitions(current, new):
    assert is_valid_transition(current, new)


@pytest.mark.parametrize("current,new", [
    ("REGISTERED", "COMPLETED"),
    ("REGISTERED", "TESTING"),
    ("PROCESSING", "REGISTERED"),
    ("COMPLETED", "PROCESSING"),
])
def test_invalid_transitions(current, new):
    assert not is_valid_transition(current, new)


def test_completed_is_final():
    assert VALID_TRANSITIONS[SampleStatus.COMPLETED] == []


def test_unknown_status_raises():
    with pytest.raises(ValueError):
        is_valid_transition("REGISTERED", "NOPE")
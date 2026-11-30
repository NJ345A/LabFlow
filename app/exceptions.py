class LabFlowError(Exception):
    """Base class for all domain errors."""


class NotFoundError(LabFlowError):
    pass


class InvalidTransitionError(LabFlowError):
    pass


class BusinessRuleError(LabFlowError):
    pass


class PermissionDeniedError(LabFlowError):
    pass
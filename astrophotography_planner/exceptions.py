"""Domain exceptions for the planner."""


class PlanningError(Exception):
    """Base class for planner errors."""


class ValidationError(PlanningError):
    """Raised when the input profile is invalid or incomplete."""


class DataUnavailableError(PlanningError):
    """Raised when a required real-time data source cannot be reached."""

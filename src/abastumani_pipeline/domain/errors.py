"""Domain-level exceptions for the Abastumani pipeline."""

from __future__ import annotations


class DomainError(Exception):
    """Base class for recoverable domain failures."""


class TimeSeriesValidationError(DomainError, ValueError):
    """Raised when a time series cannot be constructed or is malformed."""


class InsufficientDataError(DomainError, ValueError):
    """Raised when an analysis step lacks enough samples to proceed."""


class ConfigurationError(DomainError, ValueError):
    """Raised when runtime configuration is invalid."""

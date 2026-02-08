"""Custom exceptions for the Digital Data ETL pipeline."""


class ETLPipelineException(Exception):
    """Base exception for all pipeline errors."""

    pass


class ImproperlyConfigured(ETLPipelineException):
    """Raised when a required setting or configuration is missing or invalid."""

    pass

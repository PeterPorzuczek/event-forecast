"""Typed errors raised by the public API."""


class ValidationError(ValueError):
    """An event, coverage declaration, panel, or evaluation contract is invalid."""


class ModelingError(ValueError):
    """A model cannot produce a valid forecast from the admitted history."""


class OptionalDependencyError(ImportError):
    """A requested optional candidate requires an extra dependency."""

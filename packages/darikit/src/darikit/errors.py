"""Exceptions raised by DariKit."""


class DariKitError(Exception):
    """Base class for every error DariKit raises on purpose."""


class InvalidOptionError(DariKitError, ValueError):
    """An argument has a value the function does not support."""


class LexiconError(DariKitError):
    """The lexicon file is missing, malformed or internally inconsistent."""

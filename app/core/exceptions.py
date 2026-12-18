class CareerLensError(Exception):
    """Base class for all expected application errors."""


class UnsupportedFileTypeError(CareerLensError):
    pass


class DocumentParseError(CareerLensError):
    pass


class EmptyDocumentError(CareerLensError):
    pass


class SessionNotFoundError(CareerLensError):
    pass

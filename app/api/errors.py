from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import LLMError, LLMNotConfiguredError, SessionNotFoundError

_STATUS_BY_ERROR: dict[type[Exception], int] = {
    SessionNotFoundError: 404,
    LLMNotConfiguredError: 503,
    LLMError: 502,
}


def _make_handler(status_code: int):
    async def handler(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=status_code, content={"detail": str(exc)})

    return handler


def register_exception_handlers(app: FastAPI) -> None:
    for error_type, status_code in _STATUS_BY_ERROR.items():
        app.add_exception_handler(error_type, _make_handler(status_code))

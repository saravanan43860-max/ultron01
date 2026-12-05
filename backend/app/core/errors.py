import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

log = logging.getLogger("ultron.errors")


class UltronError(Exception):
    status_code = 400
    error_code = "BAD_REQUEST"
    retryable = False

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(UltronError):
    status_code = 404
    error_code = "NOT_FOUND"


class InvalidRequestError(UltronError):
    status_code = 422
    error_code = "VALIDATION_ERROR"


def _body(code: str, message: str, retryable: bool) -> dict:
    return {"success": False, "error_code": code, "message": message, "retryable": retryable}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(UltronError)
    async def _ultron(_: Request, exc: UltronError) -> JSONResponse:
        return JSONResponse(_body(exc.error_code, exc.message, exc.retryable), status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(_body("VALIDATION_ERROR", "Request validation failed.", False), status_code=422)

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.exception("Unhandled error")
        return JSONResponse(_body("INTERNAL_ERROR", "Something went wrong on the server.", True), status_code=500)


class ProviderFailure(UltronError):
    """An AI-provider failure surfaced through the REST API (code/status come from the provider layer)."""

    def __init__(self, code: str, message: str, retryable: bool, status_code: int) -> None:
        super().__init__(message)
        self.error_code = code
        self.retryable = retryable
        self.status_code = status_code

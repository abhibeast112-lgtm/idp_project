"""Every error leaves the API as {code, message, details}."""

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, details=None):
        super().__init__(message)
        self.status, self.code, self.message, self.details = status, code, message, details


def envelope(status: int, code: str, message: str, details=None, headers=None) -> JSONResponse:
    body = {"code": code, "message": message, "details": details}
    return JSONResponse(body, status_code=status, headers=headers)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    def api_error(_request, exc: ApiError):
        return envelope(exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    def validation_error(_request, exc: RequestValidationError):
        # Never echo submitted values back: they can include passwords.
        details = [{"field": e["loc"][-1], "problem": e["msg"]} for e in exc.errors()]
        return envelope(422, "VALIDATION_ERROR", "Some fields are invalid.", jsonable_encoder(details))

    @app.exception_handler(HTTPException)
    def http_error(_request, exc: HTTPException):
        return envelope(exc.status_code, "HTTP_ERROR", str(exc.detail), headers=exc.headers)

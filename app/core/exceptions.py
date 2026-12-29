from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class AppException(Exception):
    """Base exception for application errors mapped to HTTP responses."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail: str = "An unexpected error occurred"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.__class__.detail
        super().__init__(self.detail)


class BadRequestError(AppException):
    status_code = status.HTTP_400_BAD_REQUEST
    detail = "Bad request"


class InvalidToken(AppException):
    status_code = status.HTTP_401_UNAUTHORIZED
    detail = "Invalid or expired token"


class InvalidCredentials(AppException):
    status_code = status.HTTP_401_UNAUTHORIZED
    detail = "Invalid email or password"


class EmailNotVerified(AppException):
    status_code = status.HTTP_403_FORBIDDEN
    detail = "Email not verified. Please verify your email before logging in."


class ClientNotAuthorized(AppException):
    status_code = status.HTTP_403_FORBIDDEN
    detail = "You are not authorized to perform this action"


class EntityNotFound(AppException):
    status_code = status.HTTP_404_NOT_FOUND
    detail = "Resource not found"


class ConflictError(AppException):
    status_code = status.HTTP_409_CONFLICT
    detail = "Resource already exists"


class ProductNotFound(EntityNotFound):
    detail = "Product not found"


class UserNotFound(EntityNotFound):
    detail = "User not found"


class DeliveryPartnerNotAvailable(AppException):
    status_code = status.HTTP_406_NOT_ACCEPTABLE
    detail = "No Delivery Partners found"


def add_exception_handlers(app: FastAPI) -> None:
    """Register centralized exception handlers on the FastAPI app."""

    @app.exception_handler(AppException)
    async def app_exception_handler(
        request: Request, exc: AppException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
        )

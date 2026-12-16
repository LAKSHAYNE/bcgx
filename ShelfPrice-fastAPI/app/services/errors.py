"""Framework-free errors raised by the service layer.

FastAPI turns them into HTTP responses (see app/main.py). Graftcode passes them
to the caller as a rejected promise or thrown exception, with the message.
"""


class ServiceError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class AuthError(ServiceError):
    status_code = 401


class ForbiddenError(ServiceError):
    status_code = 403


class NotFoundError(ServiceError):
    status_code = 404


class ValidationError(ServiceError):
    status_code = 422

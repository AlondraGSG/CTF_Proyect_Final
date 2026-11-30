"""Errores HTTP en application/problem+json."""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

PROBLEM = "application/problem+json"


class Problem(Exception):
    def __init__(self, status: int, title: str, detail: str) -> None:
        self.status = status
        self.title = title
        self.detail = detail
        super().__init__(detail)


def problem_body(request: Request, status: int, title: str, detail: str) -> dict[str, object]:
    return {
        "type": "about:blank",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
    }


def problem_response(request: Request, exc: Problem) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status,
        content=problem_body(request, exc.status, exc.title, exc.detail),
        media_type=PROBLEM,
    )


def validation_response(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = [
        {"loc": [str(part) for part in err["loc"]], "msg": err["msg"]}
        for err in exc.errors()
    ]
    body = problem_body(request, 422, "Solicitud inválida", "Los datos no cumplen el contrato.")
    body["errors"] = errors
    return JSONResponse(status_code=422, content=body, media_type=PROBLEM)


def unexpected_response(request: Request) -> JSONResponse:
    body = problem_body(
        request,
        500,
        "Error interno",
        "La operación no pudo completarse.",
    )
    return JSONResponse(status_code=500, content=body, media_type=PROBLEM)

"""Punto de entrada de medical-records-service.

La lógica de negocio se implementa a partir de la fase 3.
"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse

SERVICE_NAME = "medical-records-service"

app = FastAPI(
    title="MediCore Medical Records",
    version="0.1.0",
    description="Esqueleto de la fase 2. Sin reglas de negocio.",
)


@app.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "ok", "service": SERVICE_NAME}


@app.get("/health/ready")
def ready() -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "status": "not_ready",
            "service": SERVICE_NAME,
            "checks": {"database": "not_configured"},
        },
    )

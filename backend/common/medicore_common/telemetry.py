"""Arranque de trazas. Sin collector el proceso sigue y no exporta."""

import os

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_configured = False


def build_provider(service_name: str, endpoint: str) -> TracerProvider:
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    return provider


def configure_telemetry(service_name: str) -> None:
    """Exporta OTLP solo si OTEL_EXPORTER_OTLP_ENDPOINT está definido.

    El collector, Jaeger y los tableros llegan en la fase 10.
    """

    global _configured
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
    if not endpoint or _configured:
        return
    trace.set_tracer_provider(build_provider(service_name, endpoint))
    _configured = True

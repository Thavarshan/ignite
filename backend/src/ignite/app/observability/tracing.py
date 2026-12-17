"""Distributed tracing with OpenTelemetry.

This module implements the OTLP trace export and the FastAPI instrumentation.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
    OTLPSpanExporter,
)
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

if TYPE_CHECKING:
    from fastapi import FastAPI


def configure_tracing(
    *,
    enabled: bool,
    service_name: str,
    endpoint: str,
) -> None:
    """Export spans over OTLP/HTTP when tracing is enabled.

    Args:
        enabled: Whether spans are exported.
        service_name: Service name attached to every span.
        endpoint: OTLP/HTTP endpoint; the SDK default when empty.
    """
    if not enabled:
        return
    provider = TracerProvider(
        resource=Resource.create({"service.name": service_name}),
    )
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint or None)),
    )
    trace.set_tracer_provider(provider)


def instrument_app(app: FastAPI, *, enabled: bool) -> None:
    """Trace the requests of ``app`` when tracing is enabled.

    Args:
        app: FastAPI application to instrument.
        enabled: Whether requests are traced.
    """
    if enabled:
        FastAPIInstrumentor.instrument_app(app)

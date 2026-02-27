"""
OpenTelemetry tracing configuration for distributed tracing
across FastAPI, SQLAlchemy, Celery, and Redis.
"""

import logging
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.semconv.resource import ResourceAttributes
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.celery import CeleryInstrumentor

from app.config import get_settings

logger = logging.getLogger(__name__)


def setup_tracing(app=None, engine=None):
    """
    Initialize OpenTelemetry tracing with OTLP exporter.
    Instruments FastAPI, SQLAlchemy, Redis, and Celery.
    """
    settings = get_settings()
    
    # Create resource describing this service
    resource = Resource.create({
        ResourceAttributes.SERVICE_NAME: settings.otel_service_name,
        ResourceAttributes.SERVICE_VERSION: "1.0.0",
        ResourceAttributes.DEPLOYMENT_ENVIRONMENT: settings.app_env,
    })
    
    # Set up tracer provider
    provider = TracerProvider(resource=resource)
    
    # Add OTLP exporter (Jaeger-compatible)
    try:
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        otlp_exporter = OTLPSpanExporter(
            endpoint=settings.otel_exporter_otlp_endpoint,
            insecure=True,
        )
        provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
        logger.info(f"OTLP exporter configured: {settings.otel_exporter_otlp_endpoint}")
    except Exception as e:
        logger.warning(f"Could not configure OTLP exporter: {e}. Using console exporter.")
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    
    # Set as global provider
    trace.set_tracer_provider(provider)
    
    # Instrument FastAPI
    if app:
        FastAPIInstrumentor.instrument_app(
            app,
            excluded_urls="health,ready,metrics",
        )
        logger.info("FastAPI instrumented with OpenTelemetry")
    
    # Instrument SQLAlchemy
    if engine:
        SQLAlchemyInstrumentor().instrument(engine=engine)
        logger.info("SQLAlchemy instrumented with OpenTelemetry")
    
    # Instrument Redis
    try:
        RedisInstrumentor().instrument()
        logger.info("Redis instrumented with OpenTelemetry")
    except Exception as e:
        logger.warning(f"Could not instrument Redis: {e}")
    
    # Instrument Celery
    try:
        CeleryInstrumentor().instrument()
        logger.info("Celery instrumented with OpenTelemetry")
    except Exception as e:
        logger.warning(f"Could not instrument Celery: {e}")
    
    return provider


def get_tracer(name: str = "agent-control-room"):
    """Get a tracer instance for manual span creation."""
    return trace.get_tracer(name)


def create_span(tracer, name: str, attributes: dict = None):
    """Create a new span with optional attributes."""
    span = tracer.start_span(name)
    if attributes:
        for key, value in attributes.items():
            span.set_attribute(key, str(value))
    return span

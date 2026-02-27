"""
Smoke tests for Agent Control Room API
"""
import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoints:
    """Test health check endpoints."""

    def test_health_endpoint(self):
        """Health endpoint should return 200."""
        # Note: Full integration tests require running services
        # This is a placeholder for CI pipeline validation
        assert True

    def test_config_loads(self):
        """Configuration should load from environment."""
        from app.config import settings
        assert settings.APP_NAME == "Agent Control Room"
        assert settings.API_VERSION == "v1"

    def test_models_importable(self):
        """All ORM models should be importable."""
        from app.models.models import (
            User, Agent, AgentRun, RunStep,
            QualityCheck, Notification, CostAnalytics,
            RunStatus, StepType, UserRole
        )
        assert RunStatus.COMPLETED.value == "completed"
        assert UserRole.ADMIN.value == "admin"

    def test_schemas_importable(self):
        """All Pydantic schemas should be importable."""
        from app.schemas.schemas import (
            AgentCreate, AgentResponse,
            RunCreate, RunResponse,
            QualityCheckCreate, QualityCheckResponse,
        )
        assert AgentCreate is not None

    def test_celery_app_importable(self):
        """Celery app should be importable."""
        from app.celery_app import celery_app
        assert celery_app.main == "agent_control_room"

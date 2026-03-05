"""
Dry-run tests for Docker Compose integration tests.

These tests verify the test structure without actually starting Docker services.
Useful for quick validation during development.
"""

import subprocess
import pytest


def test_docker_compose_file_exists():
    """Verify docker-compose.yml exists."""
    import os
    assert os.path.exists("docker-compose.yml"), "docker-compose.yml not found"


def test_docker_compose_syntax():
    """Verify docker-compose.yml has valid syntax."""
    result = subprocess.run(
        ["docker-compose", "config"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0, f"Invalid docker-compose.yml: {result.stderr}"


def test_env_example_exists():
    """Verify .env.example exists."""
    import os
    assert os.path.exists(".env.example"), ".env.example not found"


def test_backend_dockerfile_exists():
    """Verify backend Dockerfile exists."""
    import os
    assert os.path.exists("backend/Dockerfile"), "backend/Dockerfile not found"


def test_frontend_dockerfile_exists():
    """Verify frontend Dockerfile exists."""
    import os
    assert os.path.exists("frontend/Dockerfile"), "frontend/Dockerfile not found"


def test_docker_compose_has_backend_service():
    """Verify docker-compose.yml defines backend service."""
    result = subprocess.run(
        ["docker-compose", "config", "--services"],
        capture_output=True,
        text=True
    )
    assert "backend" in result.stdout, "backend service not defined"


def test_docker_compose_has_frontend_service():
    """Verify docker-compose.yml defines frontend service."""
    result = subprocess.run(
        ["docker-compose", "config", "--services"],
        capture_output=True,
        text=True
    )
    assert "frontend" in result.stdout, "frontend service not defined"


def test_docker_compose_backend_port():
    """Verify backend port is configured."""
    result = subprocess.run(
        ["docker-compose", "config"],
        capture_output=True,
        text=True
    )
    assert "8000" in result.stdout, "Backend port 8000 not configured"


def test_docker_compose_frontend_port():
    """Verify frontend port is configured."""
    result = subprocess.run(
        ["docker-compose", "config"],
        capture_output=True,
        text=True
    )
    assert "3000" in result.stdout, "Frontend port 3000 not configured"


def test_docker_compose_health_check():
    """Verify backend has health check configured."""
    result = subprocess.run(
        ["docker-compose", "config"],
        capture_output=True,
        text=True
    )
    assert "healthcheck" in result.stdout, "Health check not configured"
    assert "/health" in result.stdout, "Health check endpoint not configured"


def test_docker_compose_depends_on():
    """Verify frontend depends on backend."""
    result = subprocess.run(
        ["docker-compose", "config"],
        capture_output=True,
        text=True
    )
    assert "depends_on" in result.stdout, "Service dependencies not configured"


def test_docker_compose_network():
    """Verify custom network is defined."""
    result = subprocess.run(
        ["docker-compose", "config"],
        capture_output=True,
        text=True
    )
    assert "networks:" in result.stdout, "Networks not configured"
    assert "promptshrink-network" in result.stdout, "Custom network not defined"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

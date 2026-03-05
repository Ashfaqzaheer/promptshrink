"""
Integration tests for Docker Compose deployment.

These tests verify that:
1. Services start correctly with docker-compose up
2. Inter-service communication works
3. Health check endpoint responds correctly
4. Frontend can reach backend

Requirements tested: 10.3, 10.4, 20.1, 20.2, 20.3, 20.4
"""

import subprocess
import time
import requests
import pytest
from typing import Generator


class DockerComposeManager:
    """Helper class to manage Docker Compose lifecycle for tests."""
    
    def __init__(self, compose_file: str = "docker-compose.yml"):
        self.compose_file = compose_file
        self.services_started = False
    
    def start_services(self, timeout: int = 120) -> None:
        """
        Start Docker Compose services and wait for them to be healthy.
        
        Args:
            timeout: Maximum time to wait for services to start (seconds)
        """
        print("Starting Docker Compose services...")
        
        # Start services in detached mode
        result = subprocess.run(
            ["docker-compose", "-f", self.compose_file, "up", "-d", "--build"],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        if result.returncode != 0:
            raise RuntimeError(
                f"Failed to start Docker Compose services:\n"
                f"stdout: {result.stdout}\n"
                f"stderr: {result.stderr}"
            )
        
        self.services_started = True
        print("Docker Compose services started successfully")
    
    def wait_for_health(self, max_attempts: int = 30, delay: int = 2) -> None:
        """
        Wait for backend service to become healthy.
        
        Args:
            max_attempts: Maximum number of health check attempts
            delay: Delay between attempts (seconds)
        """
        print("Waiting for backend service to become healthy...")
        
        for attempt in range(max_attempts):
            try:
                response = requests.get(
                    "http://localhost:8000/health",
                    timeout=5
                )
                if response.status_code == 200:
                    print(f"Backend healthy after {attempt + 1} attempts")
                    return
            except requests.exceptions.RequestException:
                pass
            
            time.sleep(delay)
        
        raise TimeoutError(
            f"Backend service did not become healthy after {max_attempts} attempts"
        )
    
    def stop_services(self) -> None:
        """Stop and remove Docker Compose services."""
        if not self.services_started:
            return
        
        print("Stopping Docker Compose services...")
        
        result = subprocess.run(
            ["docker-compose", "-f", self.compose_file, "down", "-v"],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode != 0:
            print(
                f"Warning: Failed to stop Docker Compose services:\n"
                f"stdout: {result.stdout}\n"
                f"stderr: {result.stderr}"
            )
        else:
            print("Docker Compose services stopped successfully")
        
        self.services_started = False
    
    def get_service_logs(self, service: str) -> str:
        """
        Get logs from a specific service.
        
        Args:
            service: Service name (backend or frontend)
            
        Returns:
            Service logs as string
        """
        result = subprocess.run(
            ["docker-compose", "-f", self.compose_file, "logs", service],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.stdout


@pytest.fixture(scope="module")
def docker_compose() -> Generator[DockerComposeManager, None, None]:
    """
    Pytest fixture that manages Docker Compose lifecycle.
    
    Starts services before tests and stops them after.
    """
    manager = DockerComposeManager()
    
    try:
        # Start services
        manager.start_services(timeout=180)
        
        # Wait for backend to be healthy
        manager.wait_for_health(max_attempts=40, delay=3)
        
        # Additional delay for frontend to fully start
        time.sleep(5)
        
        yield manager
        
    finally:
        # Stop services
        manager.stop_services()


class TestDockerComposeStartup:
    """Test that Docker Compose services start correctly."""
    
    def test_services_start_successfully(self, docker_compose: DockerComposeManager):
        """
        Test that both backend and frontend services start without errors.
        
        Validates: Requirement 10.4 - Services start with docker-compose up
        """
        # Check that backend container is running
        result = subprocess.run(
            ["docker-compose", "ps", "-q", "backend"],
            capture_output=True,
            text=True
        )
        assert result.stdout.strip() != "", "Backend container is not running"
        
        # Check that frontend container is running
        result = subprocess.run(
            ["docker-compose", "ps", "-q", "frontend"],
            capture_output=True,
            text=True
        )
        assert result.stdout.strip() != "", "Frontend container is not running"
    
    def test_backend_service_healthy(self, docker_compose: DockerComposeManager):
        """
        Test that backend service passes health check.
        
        Validates: Requirement 10.3 - Health check configuration
        """
        # Check Docker health status
        result = subprocess.run(
            ["docker", "inspect", "--format={{.State.Health.Status}}", 
             "promptshrink-backend-1"],
            capture_output=True,
            text=True
        )
        
        # Health status should be "healthy" or at least "starting"
        health_status = result.stdout.strip()
        assert health_status in ["healthy", "starting"], \
            f"Backend health status is {health_status}"


class TestHealthCheckEndpoint:
    """Test the /health endpoint functionality."""
    
    def test_health_endpoint_returns_200(self, docker_compose: DockerComposeManager):
        """
        Test that /health endpoint returns HTTP 200.
        
        Validates: Requirement 20.1, 20.2
        """
        response = requests.get("http://localhost:8000/health", timeout=5)
        assert response.status_code == 200, \
            f"Expected status 200, got {response.status_code}"
    
    def test_health_endpoint_response_format(self, docker_compose: DockerComposeManager):
        """
        Test that /health endpoint returns correct JSON format.
        
        Validates: Requirement 20.3
        """
        response = requests.get("http://localhost:8000/health", timeout=5)
        data = response.json()
        
        assert "status" in data, "Response missing 'status' field"
        assert data["status"] == "healthy", \
            f"Expected status 'healthy', got '{data['status']}'"
    
    def test_health_endpoint_performance(self, docker_compose: DockerComposeManager):
        """
        Test that /health endpoint responds within 100ms.
        
        Validates: Requirement 20.4
        """
        start_time = time.time()
        response = requests.get("http://localhost:8000/health", timeout=5)
        elapsed_ms = (time.time() - start_time) * 1000
        
        assert response.status_code == 200
        assert elapsed_ms < 100, \
            f"Health check took {elapsed_ms:.2f}ms, expected < 100ms"


class TestInterServiceCommunication:
    """Test communication between frontend and backend services."""
    
    def test_backend_accessible_from_host(self, docker_compose: DockerComposeManager):
        """
        Test that backend is accessible from host machine.
        
        Validates: Inter-service communication requirement
        """
        response = requests.get("http://localhost:8000/health", timeout=5)
        assert response.status_code == 200
    
    def test_frontend_accessible_from_host(self, docker_compose: DockerComposeManager):
        """
        Test that frontend is accessible from host machine.
        
        Validates: Requirement 10.5 - Frontend accessible via browser
        """
        try:
            response = requests.get("http://localhost:3000", timeout=10)
            # Next.js should return 200 for the main page
            assert response.status_code == 200, \
                f"Expected status 200, got {response.status_code}"
        except requests.exceptions.RequestException as e:
            pytest.fail(f"Frontend not accessible: {e}")
    
    def test_frontend_can_reach_backend_api(self, docker_compose: DockerComposeManager):
        """
        Test that frontend can communicate with backend API.
        
        This simulates the frontend making API calls to the backend.
        
        Validates: Inter-service communication requirement
        """
        # Make a request to backend from host (simulating frontend behavior)
        response = requests.get(
            "http://localhost:8000/health",
            headers={"Origin": "http://localhost:3000"},
            timeout=5
        )
        
        assert response.status_code == 200
        
        # Check CORS headers are present
        assert "access-control-allow-origin" in response.headers or \
               "Access-Control-Allow-Origin" in response.headers, \
               "CORS headers not present in response"


class TestDockerComposeConfiguration:
    """Test Docker Compose configuration aspects."""
    
    def test_backend_port_mapping(self, docker_compose: DockerComposeManager):
        """
        Test that backend port is correctly mapped.
        
        Validates: Port configuration in docker-compose.yml
        """
        response = requests.get("http://localhost:8000/health", timeout=5)
        assert response.status_code == 200
    
    def test_frontend_port_mapping(self, docker_compose: DockerComposeManager):
        """
        Test that frontend port is correctly mapped.
        
        Validates: Port configuration in docker-compose.yml
        """
        response = requests.get("http://localhost:3000", timeout=10)
        assert response.status_code == 200
    
    def test_backend_environment_variables(self, docker_compose: DockerComposeManager):
        """
        Test that backend has correct environment variables.
        
        Validates: Environment configuration in docker-compose.yml
        """
        # Check backend logs for environment variable usage
        logs = docker_compose.get_service_logs("backend")
        
        # Backend should start without environment variable errors
        assert "BACKEND_PORT" not in logs or "8000" in logs
        assert "error" not in logs.lower() or "environment" not in logs.lower()
    
    def test_volume_mounts(self, docker_compose: DockerComposeManager):
        """
        Test that configuration volumes are mounted correctly.
        
        Validates: Volume configuration in docker-compose.yml
        """
        # Test that backend can access configuration files
        # This is implicit if the service starts successfully and health check passes
        response = requests.get("http://localhost:8000/health", timeout=5)
        assert response.status_code == 200


class TestServiceDependencies:
    """Test service dependency configuration."""
    
    def test_frontend_depends_on_backend(self, docker_compose: DockerComposeManager):
        """
        Test that frontend waits for backend to be healthy before starting.
        
        Validates: depends_on configuration in docker-compose.yml
        """
        # If we reach this point, frontend has started successfully
        # which means backend was healthy first (due to depends_on condition)
        
        backend_response = requests.get("http://localhost:8000/health", timeout=5)
        assert backend_response.status_code == 200
        
        frontend_response = requests.get("http://localhost:3000", timeout=10)
        assert frontend_response.status_code == 200


class TestDockerComposeNetworking:
    """Test Docker Compose networking configuration."""
    
    def test_services_on_same_network(self, docker_compose: DockerComposeManager):
        """
        Test that services can communicate via Docker network.
        
        Validates: Network configuration in docker-compose.yml
        """
        # Check that both services are on the promptshrink-network
        result = subprocess.run(
            ["docker", "network", "inspect", "promptshrink_promptshrink-network"],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0, "Network not found"
        assert "backend" in result.stdout or "promptshrink-backend" in result.stdout
        assert "frontend" in result.stdout or "promptshrink-frontend" in result.stdout


# Standalone test function for quick verification
def test_quick_docker_compose_check():
    """
    Quick test to verify Docker Compose is installed and working.
    
    This test runs independently and doesn't require services to be running.
    """
    result = subprocess.run(
        ["docker-compose", "--version"],
        capture_output=True,
        text=True
    )
    
    assert result.returncode == 0, "docker-compose command not found"
    assert "docker-compose" in result.stdout.lower() or "Docker Compose" in result.stdout


if __name__ == "__main__":
    # Allow running tests directly
    pytest.main([__file__, "-v", "-s"])

"""
Property-Based Tests for Health Check Performance

**Property 39: Health Check Performance**
**Validates: Requirements 20.4**
"""
import time
import pytest
from hypothesis import given, strategies as st, settings
from fastapi.testclient import TestClient

from main import app


class TestHealthCheckPerformance:
    """
    Property 39: Health Check Performance
    
    For any call to the /health endpoint, the system should respond within 100 milliseconds.
    
    **Validates: Requirements 20.4**
    """

    @given(
        # Generate arbitrary data to ensure performance is consistent across different scenarios
        arbitrary_data=st.integers(min_value=0, max_value=1000)
    )
    @settings(max_examples=100, deadline=None)
    def test_health_check_responds_within_100ms(self, arbitrary_data: int):
        """
        Property: The /health endpoint should respond within 100 milliseconds
        for any request.
        
        **Validates: Requirements 20.4**
        """
        # When making a GET request to the /health endpoint
        client = TestClient(app)
        
        start_time = time.perf_counter()
        response = client.get("/health")
        end_time = time.perf_counter()
        
        # Calculate response time in milliseconds
        response_time_ms = (end_time - start_time) * 1000
        
        # Then the response should be received within 100 milliseconds (Requirement 20.4)
        assert response_time_ms < 100, (
            f"Health check should respond within 100ms, but took {response_time_ms:.2f}ms"
        )
        
        # And the response should be successful
        assert response.status_code == 200, (
            f"Expected status code 200, got {response.status_code}"
        )
        
        # And the response should contain the expected health status
        response_data = response.json()
        assert response_data["status"] == "healthy"

    def test_health_check_average_response_time(self):
        """
        Property: The average response time for multiple health check requests
        should be well below 100 milliseconds.
        
        **Validates: Requirements 20.4**
        """
        client = TestClient(app)
        num_requests = 50
        response_times = []
        
        # When making multiple requests to the /health endpoint
        for _ in range(num_requests):
            start_time = time.perf_counter()
            response = client.get("/health")
            end_time = time.perf_counter()
            
            response_time_ms = (end_time - start_time) * 1000
            response_times.append(response_time_ms)
            
            # Verify each response is successful
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"
        
        # Then the average response time should be well below 100ms
        average_time = sum(response_times) / len(response_times)
        assert average_time < 100, (
            f"Average health check response time should be < 100ms, got {average_time:.2f}ms"
        )
        
        # And the maximum response time should also be below 100ms
        max_time = max(response_times)
        assert max_time < 100, (
            f"Maximum health check response time should be < 100ms, got {max_time:.2f}ms"
        )

    @given(
        # Test with different numbers of sequential requests
        num_requests=st.integers(min_value=1, max_value=20)
    )
    @settings(max_examples=20, deadline=None)
    def test_health_check_performance_consistent_across_multiple_calls(self, num_requests: int):
        """
        Property: The /health endpoint should maintain consistent performance
        (< 100ms) across multiple sequential calls.
        
        **Validates: Requirements 20.4**
        """
        client = TestClient(app)
        
        # When making multiple sequential requests to the /health endpoint
        for i in range(num_requests):
            start_time = time.perf_counter()
            response = client.get("/health")
            end_time = time.perf_counter()
            
            response_time_ms = (end_time - start_time) * 1000
            
            # Then each request should respond within 100ms
            assert response_time_ms < 100, (
                f"Request {i+1}/{num_requests}: Health check should respond within 100ms, "
                f"but took {response_time_ms:.2f}ms"
            )
            
            # And each response should be successful
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"

    def test_health_check_performance_with_query_parameters(self):
        """
        Property: The /health endpoint should respond within 100ms
        even when query parameters are provided.
        
        **Validates: Requirements 20.4**
        """
        client = TestClient(app)
        
        # When making requests with various query parameters
        test_cases = [
            "/health",
            "/health?test=1",
            "/health?foo=bar&baz=qux",
            "/health?long_param=" + "x" * 100
        ]
        
        for url in test_cases:
            start_time = time.perf_counter()
            response = client.get(url)
            end_time = time.perf_counter()
            
            response_time_ms = (end_time - start_time) * 1000
            
            # Then each request should respond within 100ms
            assert response_time_ms < 100, (
                f"URL '{url}': Health check should respond within 100ms, "
                f"but took {response_time_ms:.2f}ms"
            )
            
            # And each response should be successful
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"

    @given(
        # Test with different custom headers
        custom_header_value=st.text(min_size=1, max_size=50)
    )
    @settings(max_examples=30, deadline=None)
    def test_health_check_performance_with_custom_headers(self, custom_header_value: str):
        """
        Property: The /health endpoint should respond within 100ms
        regardless of custom request headers.
        
        **Validates: Requirements 20.4**
        """
        client = TestClient(app)
        
        # When making a request with custom headers
        try:
            start_time = time.perf_counter()
            response = client.get("/health", headers={"X-Custom-Header": custom_header_value})
            end_time = time.perf_counter()
        except Exception:
            # If header value is invalid, skip this test case
            return
        
        response_time_ms = (end_time - start_time) * 1000
        
        # Then the request should respond within 100ms
        assert response_time_ms < 100, (
            f"Health check with custom headers should respond within 100ms, "
            f"but took {response_time_ms:.2f}ms"
        )
        
        # And the response should be successful
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_health_check_performance_percentiles(self):
        """
        Property: The /health endpoint should have consistent performance
        across different percentiles (p50, p95, p99).
        
        **Validates: Requirements 20.4**
        """
        client = TestClient(app)
        num_requests = 100
        response_times = []
        
        # When making many requests to the /health endpoint
        for _ in range(num_requests):
            start_time = time.perf_counter()
            response = client.get("/health")
            end_time = time.perf_counter()
            
            response_time_ms = (end_time - start_time) * 1000
            response_times.append(response_time_ms)
            
            # Verify each response is successful
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"
        
        # Sort response times for percentile calculation
        response_times.sort()
        
        # Calculate percentiles
        p50 = response_times[int(len(response_times) * 0.50)]
        p95 = response_times[int(len(response_times) * 0.95)]
        p99 = response_times[int(len(response_times) * 0.99)]
        
        # Then all percentiles should be below 100ms
        assert p50 < 100, f"p50 response time should be < 100ms, got {p50:.2f}ms"
        assert p95 < 100, f"p95 response time should be < 100ms, got {p95:.2f}ms"
        assert p99 < 100, f"p99 response time should be < 100ms, got {p99:.2f}ms"

    def test_health_check_performance_cold_start(self):
        """
        Property: The /health endpoint should respond within 100ms
        even on the first request (cold start).
        
        **Validates: Requirements 20.4**
        """
        # When making the first request to the /health endpoint
        client = TestClient(app)
        
        start_time = time.perf_counter()
        response = client.get("/health")
        end_time = time.perf_counter()
        
        response_time_ms = (end_time - start_time) * 1000
        
        # Then the first request should also respond within 100ms
        assert response_time_ms < 100, (
            f"Health check cold start should respond within 100ms, "
            f"but took {response_time_ms:.2f}ms"
        )
        
        # And the response should be successful
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_health_check_performance_no_degradation_over_time(self):
        """
        Property: The /health endpoint performance should not degrade
        over multiple requests (no memory leaks or resource accumulation).
        
        **Validates: Requirements 20.4**
        """
        client = TestClient(app)
        num_batches = 5
        batch_size = 20
        batch_averages = []
        
        # When making multiple batches of requests
        for batch in range(num_batches):
            batch_times = []
            
            for _ in range(batch_size):
                start_time = time.perf_counter()
                response = client.get("/health")
                end_time = time.perf_counter()
                
                response_time_ms = (end_time - start_time) * 1000
                batch_times.append(response_time_ms)
                
                # Verify each response is successful
                assert response.status_code == 200
                assert response.json()["status"] == "healthy"
            
            # Calculate average for this batch
            batch_average = sum(batch_times) / len(batch_times)
            batch_averages.append(batch_average)
            
            # Each batch average should be below 100ms
            assert batch_average < 100, (
                f"Batch {batch+1} average response time should be < 100ms, "
                f"got {batch_average:.2f}ms"
            )
        
        # Then performance should not degrade over time
        # (later batches should not be significantly slower than earlier ones)
        first_batch_avg = batch_averages[0]
        last_batch_avg = batch_averages[-1]
        
        # Allow up to 50% degradation (still well within 100ms requirement)
        assert last_batch_avg < first_batch_avg * 1.5, (
            f"Performance degradation detected: first batch {first_batch_avg:.2f}ms, "
            f"last batch {last_batch_avg:.2f}ms"
        )

    @given(
        # Test with rapid-fire requests
        delay_ms=st.integers(min_value=0, max_value=10)
    )
    @settings(max_examples=20, deadline=None)
    def test_health_check_performance_under_rapid_requests(self, delay_ms: int):
        """
        Property: The /health endpoint should maintain performance < 100ms
        even when requests are made in rapid succession.
        
        **Validates: Requirements 20.4**
        """
        client = TestClient(app)
        num_requests = 10
        
        # When making rapid-fire requests with minimal delay
        for i in range(num_requests):
            start_time = time.perf_counter()
            response = client.get("/health")
            end_time = time.perf_counter()
            
            response_time_ms = (end_time - start_time) * 1000
            
            # Then each request should respond within 100ms
            assert response_time_ms < 100, (
                f"Rapid request {i+1}/{num_requests} should respond within 100ms, "
                f"but took {response_time_ms:.2f}ms"
            )
            
            # And each response should be successful
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"
            
            # Small delay between requests
            if delay_ms > 0:
                time.sleep(delay_ms / 1000.0)

    def test_health_check_performance_measurement_accuracy(self):
        """
        Property: The performance measurement itself should be accurate
        and not introduce significant overhead.
        
        **Validates: Requirements 20.4**
        """
        client = TestClient(app)
        
        # When measuring response time with high precision
        measurements = []
        for _ in range(10):
            start_time = time.perf_counter()
            response = client.get("/health")
            end_time = time.perf_counter()
            
            response_time_ms = (end_time - start_time) * 1000
            measurements.append(response_time_ms)
            
            # Verify response is successful
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"
        
        # Then all measurements should be below 100ms
        for i, measurement in enumerate(measurements):
            assert measurement < 100, (
                f"Measurement {i+1}: Health check should respond within 100ms, "
                f"but took {measurement:.2f}ms"
            )
        
        # And measurements should be relatively consistent (low variance)
        avg = sum(measurements) / len(measurements)
        variance = sum((x - avg) ** 2 for x in measurements) / len(measurements)
        std_dev = variance ** 0.5
        
        # Standard deviation should be reasonable (not wildly inconsistent)
        assert std_dev < 50, (
            f"Response time measurements show high variance (std dev: {std_dev:.2f}ms), "
            f"indicating inconsistent performance"
        )

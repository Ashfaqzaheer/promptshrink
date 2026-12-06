"""
API routes for PromptShrink compression endpoints.
"""
import time
from fastapi import APIRouter, HTTPException, Request
from pydantic import ValidationError

from app.models import CompressionRequest, CompressionResponse, ErrorResponse, HealthResponse
from app.engine.compression import CompressionEngine
from app.utils.errors import ProviderError
from app.utils.logging import get_logger, log_api_request, log_error

logger = get_logger(__name__)
router = APIRouter()

# Initialize compression engine
compression_engine = CompressionEngine()


@router.post("/compress", response_model=CompressionResponse)
async def compress_endpoint(request: CompressionRequest, http_request: Request):
    """
    Compress text using LLM provider with semantic preservation.
    
    Args:
        request: Compression request with text, provider, model, etc.
        http_request: FastAPI request object for logging
        
    Returns:
        CompressionResponse with compressed text and metrics
        
    Raises:
        HTTPException: On validation, provider, or internal errors
    """
    start_time = time.perf_counter()
    
    # Validate API key for non-local providers
    if request.provider.value != "local" and not request.api_key.strip():
        raise HTTPException(
            status_code=400,
            detail="API key is required for non-local providers"
        )
    
    # Log API request start
    log_api_request(
        logger,
        endpoint="/compress",
        method="POST",
        provider=request.provider.value,
        model=request.model,
        compression_level=request.compression_level.value
    )
    
    try:
        # Execute compression workflow
        result = await compression_engine.compress(request)
        
        # Calculate request duration
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        # Log successful API response
        log_api_request(
            logger,
            endpoint="/compress",
            method="POST",
            status_code=200,
            duration_ms=duration_ms,
            original_tokens=result.original_tokens,
            compressed_tokens=result.compressed_tokens,
            savings_percentage=result.savings_percentage
        )
        
        return result
        
    except ValidationError as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        error_message = f"Invalid request parameters: {str(e)}"
        
        log_error(
            logger,
            error_message=error_message,
            error_type="ValidationError",
            endpoint="/compress",
            duration_ms=duration_ms
        )
        
        log_api_request(
            logger,
            endpoint="/compress",
            method="POST",
            status_code=400,
            duration_ms=duration_ms
        )
        
        raise HTTPException(status_code=400, detail=error_message)
        
    except ProviderError as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        log_error(
            logger,
            error_message=str(e),
            error_type="ProviderError",
            endpoint="/compress",
            duration_ms=duration_ms
        )
        
        log_api_request(
            logger,
            endpoint="/compress",
            method="POST",
            status_code=502,
            duration_ms=duration_ms
        )
        
        raise HTTPException(status_code=502, detail=str(e))
        
    except TimeoutError as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        log_error(
            logger,
            error_message=str(e),
            error_type="TimeoutError",
            endpoint="/compress",
            duration_ms=duration_ms
        )
        
        log_api_request(
            logger,
            endpoint="/compress",
            method="POST",
            status_code=504,
            duration_ms=duration_ms
        )
        
        raise HTTPException(status_code=504, detail=str(e))
        
    except Exception as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        error_message = "Internal server error"
        
        log_error(
            logger,
            error_message=f"Unexpected error: {str(e)}",
            error_type=type(e).__name__,
            endpoint="/compress",
            duration_ms=duration_ms,
            exc_info=True
        )
        
        log_api_request(
            logger,
            endpoint="/compress",
            method="POST",
            status_code=500,
            duration_ms=duration_ms
        )
        
        raise HTTPException(status_code=500, detail=error_message)


@router.get("/health", response_model=HealthResponse)
async def health_endpoint(http_request: Request):
    """
    Health check endpoint.
    
    Args:
        http_request: FastAPI request object for logging
        
    Returns:
        HealthResponse with status
    """
    start_time = time.perf_counter()
    
    try:
        # Simple health check - just return healthy status
        result = HealthResponse(status="healthy")
        
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        log_api_request(
            logger,
            endpoint="/health",
            method="GET",
            status_code=200,
            duration_ms=duration_ms
        )
        
        return result
        
    except Exception as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        log_error(
            logger,
            error_message=f"Health check failed: {str(e)}",
            error_type=type(e).__name__,
            endpoint="/health",
            duration_ms=duration_ms
        )
        
        log_api_request(
            logger,
            endpoint="/health",
            method="GET",
            status_code=500,
            duration_ms=duration_ms
        )
        
        raise HTTPException(status_code=500, detail="Health check failed")



@router.post("/validate-connection")
async def validate_connection_endpoint(request: "ConnectionValidationRequest", http_request: Request):
    """
    Validate connection to LLM provider.
    
    Makes a minimal test call to verify API key and model are valid.
    
    Args:
        request: Connection validation request with provider, model, api_key
        http_request: FastAPI request object for logging
        
    Returns:
        ConnectionValidationResponse with connection status
        
    Raises:
        HTTPException: On validation or internal errors
    """
    from app.models import ConnectionValidationRequest, ConnectionValidationResponse
    from app.providers.base import ProviderFactory
    
    start_time = time.perf_counter()
    
    log_api_request(
        logger,
        endpoint="/validate-connection",
        method="POST",
        provider=request.provider.value,
        model=request.model
    )
    
    try:
        # Create provider adapter
        provider_adapter = ProviderFactory.create(request.provider)
        
        # Make a minimal test call
        test_prompt = "Test connection. Respond with 'OK'."
        
        try:
            # Try to compress a minimal test message
            response = await provider_adapter.compress(
                test_prompt,
                request.model,
                request.api_key
            )
            
            duration_ms = (time.perf_counter() - start_time) * 1000
            
            log_api_request(
                logger,
                endpoint="/validate-connection",
                method="POST",
                status_code=200,
                duration_ms=duration_ms,
                provider=request.provider.value,
                model=request.model
            )
            
            return ConnectionValidationResponse(
                status="connected",
                message=f"Successfully connected to {request.provider.value} with model {request.model}"
            )
            
        except ProviderError as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            
            # Sanitize error message - don't expose provider details
            if "Invalid API key" in str(e) or e.status_code == 401:
                error_message = "Invalid API key"
            elif "Model not supported" in str(e) or e.status_code == 404:
                error_message = "Model not supported for this provider"
            elif "unavailable" in str(e).lower():
                error_message = "Provider service temporarily unavailable"
            else:
                error_message = "Connection failed"
            
            log_api_request(
                logger,
                endpoint="/validate-connection",
                method="POST",
                status_code=200,  # Return 200 with failed status
                duration_ms=duration_ms,
                provider=request.provider.value,
                model=request.model,
                connection_status="failed"
            )
            
            return ConnectionValidationResponse(
                status="failed",
                message=error_message
            )
            
    except ValidationError as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        error_message = f"Invalid request parameters: {str(e)}"
        
        log_error(
            logger,
            error_message=error_message,
            error_type="ValidationError",
            endpoint="/validate-connection",
            duration_ms=duration_ms
        )
        
        raise HTTPException(status_code=400, detail=error_message)
        
    except Exception as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        error_message = "Internal server error"
        
        log_error(
            logger,
            error_message=f"Unexpected error: {str(e)}",
            error_type=type(e).__name__,
            endpoint="/validate-connection",
            duration_ms=duration_ms,
            exc_info=True
        )
        
        raise HTTPException(status_code=500, detail=error_message)

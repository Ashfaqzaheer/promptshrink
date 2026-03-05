"""
Property-Based Tests for Provider Routing

**Validates: Requirements 6.3**
"""
import pytest
from hypothesis import given, strategies as st

from app.models import Provider
from app.providers.base import ProviderFactory, ProviderAdapter
from app.providers.openai_adapter import OpenAIAdapter
from app.providers.anthropic_adapter import AnthropicAdapter
from app.providers.local_adapter import LocalAdapter


# Strategy for generating valid providers
valid_providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])


class TestProviderRouting:
    """
    Property 20: Provider Routing
    
    For any valid provider value (openai, anthropic, local), the Provider_Adapter
    should route the request to the corresponding provider implementation.
    """

    @given(provider=valid_providers)
    def test_factory_returns_correct_adapter_type(self, provider: Provider):
        """
        Property: ProviderFactory.create() returns the correct adapter type for each provider.
        
        **Validates: Requirements 6.3**
        """
        # When creating a provider adapter for a valid provider
        adapter = ProviderFactory.create(provider)
        
        # Then the adapter should be an instance of ProviderAdapter
        assert isinstance(adapter, ProviderAdapter)
        
        # And it should be the correct concrete implementation
        if provider == Provider.OPENAI:
            assert isinstance(adapter, OpenAIAdapter)
            assert type(adapter).__name__ == "OpenAIAdapter"
        elif provider == Provider.ANTHROPIC:
            assert isinstance(adapter, AnthropicAdapter)
            assert type(adapter).__name__ == "AnthropicAdapter"
        elif provider == Provider.LOCAL:
            assert isinstance(adapter, LocalAdapter)
            assert type(adapter).__name__ == "LocalAdapter"

    @given(provider=valid_providers)
    def test_factory_returns_adapter_with_required_methods(self, provider: Provider):
        """
        Property: All provider adapters have compress() and validate() methods.
        
        **Validates: Requirements 6.3, 6.1**
        """
        # When creating a provider adapter for any valid provider
        adapter = ProviderFactory.create(provider)
        
        # Then the adapter should have the required methods
        assert hasattr(adapter, 'compress')
        assert hasattr(adapter, 'validate')
        assert callable(adapter.compress)
        assert callable(adapter.validate)

    def test_openai_provider_routes_to_openai_adapter(self):
        """
        Property: Provider.OPENAI routes to OpenAIAdapter.
        
        **Validates: Requirements 6.3**
        """
        # When creating an adapter for OpenAI provider
        adapter = ProviderFactory.create(Provider.OPENAI)
        
        # Then it should be an OpenAIAdapter instance
        assert isinstance(adapter, OpenAIAdapter)
        assert not isinstance(adapter, AnthropicAdapter)
        assert not isinstance(adapter, LocalAdapter)

    def test_anthropic_provider_routes_to_anthropic_adapter(self):
        """
        Property: Provider.ANTHROPIC routes to AnthropicAdapter.
        
        **Validates: Requirements 6.3**
        """
        # When creating an adapter for Anthropic provider
        adapter = ProviderFactory.create(Provider.ANTHROPIC)
        
        # Then it should be an AnthropicAdapter instance
        assert isinstance(adapter, AnthropicAdapter)
        assert not isinstance(adapter, OpenAIAdapter)
        assert not isinstance(adapter, LocalAdapter)

    def test_local_provider_routes_to_local_adapter(self):
        """
        Property: Provider.LOCAL routes to LocalAdapter.
        
        **Validates: Requirements 6.3**
        """
        # When creating an adapter for Local provider
        adapter = ProviderFactory.create(Provider.LOCAL)
        
        # Then it should be a LocalAdapter instance
        assert isinstance(adapter, LocalAdapter)
        assert not isinstance(adapter, OpenAIAdapter)
        assert not isinstance(adapter, AnthropicAdapter)

    @given(provider=valid_providers)
    def test_factory_creates_new_instance_each_time(self, provider: Provider):
        """
        Property: ProviderFactory.create() returns a new instance on each call.
        
        **Validates: Requirements 6.3**
        """
        # When creating multiple adapters for the same provider
        adapter1 = ProviderFactory.create(provider)
        adapter2 = ProviderFactory.create(provider)
        
        # Then they should be different instances (not singletons)
        assert adapter1 is not adapter2
        assert type(adapter1) == type(adapter2)

    @given(provider=valid_providers)
    def test_routing_is_deterministic(self, provider: Provider):
        """
        Property: The same provider always routes to the same adapter type.
        
        **Validates: Requirements 6.3**
        """
        # When creating adapters for the same provider multiple times
        adapter1 = ProviderFactory.create(provider)
        adapter2 = ProviderFactory.create(provider)
        adapter3 = ProviderFactory.create(provider)
        
        # Then all adapters should be of the same type
        assert type(adapter1) == type(adapter2) == type(adapter3)

    def test_invalid_provider_raises_value_error(self):
        """
        Property: Invalid provider values raise ValueError.
        
        **Validates: Requirements 6.3**
        """
        # When attempting to create an adapter with an invalid provider
        # We need to bypass type checking to test runtime behavior
        with pytest.raises(ValueError) as exc_info:
            # Create a mock invalid provider by manipulating the enum
            class InvalidProvider:
                def __eq__(self, other):
                    return False
            
            ProviderFactory.create(InvalidProvider())  # type: ignore
        
        # Then a ValueError should be raised
        assert "Unknown provider" in str(exc_info.value)

    @given(provider=valid_providers)
    def test_all_providers_implement_common_interface(self, provider: Provider):
        """
        Property: All provider adapters implement the ProviderAdapter interface.
        
        **Validates: Requirements 6.1, 6.3**
        """
        # When creating an adapter for any provider
        adapter = ProviderFactory.create(provider)
        
        # Then it should be a subclass of ProviderAdapter
        assert isinstance(adapter, ProviderAdapter)
        
        # And it should implement the abstract methods
        # (Python will raise TypeError at instantiation if abstract methods aren't implemented)
        assert hasattr(adapter, 'compress')
        assert hasattr(adapter, 'validate')

    def test_factory_supports_all_provider_enum_values(self):
        """
        Property: ProviderFactory supports all values in the Provider enum.
        
        **Validates: Requirements 6.3**
        """
        # When iterating through all Provider enum values
        for provider in Provider:
            # Then the factory should be able to create an adapter for each
            adapter = ProviderFactory.create(provider)
            assert isinstance(adapter, ProviderAdapter)

    @given(provider=valid_providers)
    def test_adapter_type_matches_provider_name(self, provider: Provider):
        """
        Property: Adapter class name corresponds to provider value.
        
        **Validates: Requirements 6.3**
        """
        # When creating an adapter for a provider
        adapter = ProviderFactory.create(provider)
        adapter_class_name = type(adapter).__name__.lower()
        
        # Then the adapter class name should contain the provider name
        if provider == Provider.OPENAI:
            assert "openai" in adapter_class_name
        elif provider == Provider.ANTHROPIC:
            assert "anthropic" in adapter_class_name
        elif provider == Provider.LOCAL:
            assert "local" in adapter_class_name

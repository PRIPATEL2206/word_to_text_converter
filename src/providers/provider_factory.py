"""Speech provider factory - creates provider instances by name."""
from __future__ import annotations

from loguru import logger

from src.domain.interfaces.speech_provider import ISpeechProvider
from src.domain.models.enums import SpeechProvider


class SpeechProviderFactory:
    """Factory for creating speech provider instances.

    Supports runtime provider switching without changing business logic.
    """

    _providers: dict[str, type] = {}

    @classmethod
    def register(cls, provider_type: SpeechProvider, provider_class: type) -> None:
        """Register a provider class."""
        cls._providers[provider_type.value] = provider_class
        logger.info(f"Registered speech provider: {provider_type.value}")

    @classmethod
    def create(cls, provider_type: str, **kwargs) -> ISpeechProvider:
        """Create a provider instance.

        Args:
            provider_type: Provider type string (e.g., 'faster_whisper').
            **kwargs: Provider-specific configuration.

        Returns:
            Initialized speech provider instance.

        Raises:
            ValueError: If provider type is not registered.
        """
        if provider_type not in cls._providers:
            available = list(cls._providers.keys())
            raise ValueError(
                f"Unknown provider '{provider_type}'. Available: {available}"
            )

        provider_class = cls._providers[provider_type]
        provider = provider_class(**kwargs)
        logger.info(f"Created speech provider: {provider_type}")
        return provider

    @classmethod
    def get_available_providers(cls) -> list[str]:
        """Get list of registered provider names."""
        return list(cls._providers.keys())

    @classmethod
    def is_available(cls, provider_type: str) -> bool:
        """Check if a provider type is registered."""
        return provider_type in cls._providers


# Auto-register providers on import
def _register_all_providers() -> None:
    """Register all available providers."""
    try:
        from src.providers.faster_whisper.provider import FasterWhisperProvider
        SpeechProviderFactory.register(SpeechProvider.FASTER_WHISPER, FasterWhisperProvider)
    except ImportError:
        logger.warning("Faster-Whisper provider not available (missing dependencies)")

    try:
        from src.providers.windows_speech.provider import WindowsSpeechProvider
        SpeechProviderFactory.register(SpeechProvider.WINDOWS_SPEECH, WindowsSpeechProvider)
    except ImportError:
        logger.warning("Windows Speech provider not available")

    try:
        from src.providers.azure_speech.provider import AzureSpeechProvider
        SpeechProviderFactory.register(SpeechProvider.AZURE_SPEECH, AzureSpeechProvider)
    except ImportError:
        logger.warning("Azure Speech provider not available (missing dependencies)")


_register_all_providers()

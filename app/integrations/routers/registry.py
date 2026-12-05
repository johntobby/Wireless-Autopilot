"""Router adapter registry."""

from __future__ import annotations

from typing import Optional, Type

from app.integrations.routers.base import RouterAdapter


class RouterRegistry:
    """Registry of available router adapters."""

    _adapters: dict[str, Type[RouterAdapter]] = {}

    @classmethod
    def register(cls, manufacturer: str, adapter_class: Type[RouterAdapter]) -> None:
        """Register a router adapter class."""
        cls._adapters[manufacturer.lower()] = adapter_class

    @classmethod
    def get(cls, manufacturer: str) -> Optional[Type[RouterAdapter]]:
        """Get adapter class for manufacturer."""
        return cls._adapters.get(manufacturer.lower())

    @classmethod
    def list_manufacturers(cls) -> list[str]:
        """List registered manufacturers."""
        return list(cls._adapters.keys())

    @classmethod
    def create(cls, manufacturer: str, *args, **kwargs) -> Optional[RouterAdapter]:
        """Create adapter instance for manufacturer."""
        adapter_class = cls.get(manufacturer)
        if adapter_class:
            return adapter_class(*args, **kwargs)
        return None


def register_router_adapter(manufacturer: str, adapter_class: Type[RouterAdapter]) -> None:
    """Convenience function to register adapter."""
    RouterRegistry.register(manufacturer, adapter_class)
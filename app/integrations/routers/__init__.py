"""Router integrations for Wireless Autopilot.

This package provides modular adapter classes for different router brands/models.
"""

from __future__ import annotations

from app.integrations.routers.base import RouterAdapter, RouterInfo, ConnectedDevice, RadioInfo
from app.integrations.routers.discovery import discover_router, identify_router_model
from app.integrations.routers.registry import RouterRegistry, register_router_adapter
from app.integrations.routers.jiofiber import JioFiberAdapter

# Register JioFiber adapter
RouterRegistry.register("jiofiber", JioFiberAdapter)

__all__ = [
    "RouterAdapter",
    "RouterInfo",
    "ConnectedDevice",
    "RadioInfo",
    "discover_router",
    "identify_router_model",
    "RouterRegistry",
    "register_router_adapter",
    "JioFiberAdapter",
]
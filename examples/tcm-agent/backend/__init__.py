"""Backend modules for TCM Agent.

This package contains all backend-related components:
- FilesystemBackend: Persistent file storage
- Model Manager: Multi-model configuration and switching
- Reports API: Report viewing and downloading endpoints
- Tools: TCM and health report analysis tools
"""

from deepagents.backends import FilesystemBackend

# Re-export model manager functions
from .model_manager import (
    create_model_from_config,
    list_available_models,
    load_model_config,
)

# Re-export reports router
from .reports import router as reports_router

__all__ = [
    "FilesystemBackend",
    "load_model_config",
    "create_model_from_config",
    "list_available_models",
    "reports_router",
]

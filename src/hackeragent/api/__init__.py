"""FastAPI application for HackerAgent.

Provides the web API interface. Phase 1 establishes a minimal skeleton
with a health endpoint. Phase 10 (Dashboard) will add real routes.
"""

from hackeragent.api.app import app

__all__ = ["app"]

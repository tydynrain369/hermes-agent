# Neutral home for the session-search core + CSV helpers used by both the dashboard router
# and the aiohttp gateway platform. Importing this module must not pull in the FastAPI stack.
from hermes_cli.web_routers.sessions import search_sessions_core

__all__ = ["search_sessions_core"]

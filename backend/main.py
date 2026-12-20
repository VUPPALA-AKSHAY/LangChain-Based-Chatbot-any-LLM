"""Application entry point: run with uvicorn main:app from the backend directory."""
try:
    from folio.routes import app
except ModuleNotFoundError:
    from backend.folio.routes import app

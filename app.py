"""Legacy entrypoint — use apps.api.main:app in production."""
from apps.api.main import app

__all__ = ["app"]

if __name__ == "__main__":
    import os
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8080))
    uvicorn.run("app:app", host=host, port=port, reload=False)
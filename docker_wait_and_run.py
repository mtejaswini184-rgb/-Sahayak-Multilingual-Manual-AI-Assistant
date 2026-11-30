"""Start the SAHAYAK API. The app initializes its SQLite database on startup."""
import os
import sys
os.environ.setdefault("DATABASE_URL", "sqlite:////app/db/sahayak.db")
os.execvp(sys.executable, [sys.executable, "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"])

"""Railway entry point — starts the FastAPI app."""
import sys
import os

print(f"[startup] Python {sys.version}  |  cwd={os.getcwd()}  |  PORT={os.getenv('PORT', 'unset')}", flush=True)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from app.web.main import app
    print(f"[startup] OK — {len(app.routes)} routes loaded", flush=True)
except Exception as e:
    print(f"[startup] FATAL: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)

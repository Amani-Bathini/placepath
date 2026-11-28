import os
import sys
from pathlib import Path

# Add backend directory to sys.path so 'app' and 'services' are directly importable
ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app import create_app

app = create_app(os.environ.get("FLASK_ENV", "development"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n========================================================")
    print(f"🚀 PlacePath Portal is running at: http://127.0.0.1:{port}")
    print(f"   - Landing Page: http://127.0.0.1:{port}/")
    print(f"   - Sign In:     http://127.0.0.1:{port}/login")
    print(f"   - Register:    http://127.0.0.1:{port}/register")
    print(f"   - API Health:  http://127.0.0.1:{port}/api/health")
    print(f"========================================================\n")
    app.run(host="127.0.0.1", port=port, debug=app.config.get("DEBUG", True))

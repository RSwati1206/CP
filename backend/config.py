import os

_ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
_ENV_PATH = os.path.join(_ROOT_DIR, '.env')

try:
    from dotenv import load_dotenv
    load_dotenv(_ENV_PATH)
except ImportError:
    if os.path.isfile(_ENV_PATH):
        with open(_ENV_PATH, 'r', encoding='utf-8') as _f:
            for _line in _f:
                _line = _line.strip()
                if _line and not _line.startswith('#') and '=' in _line:
                    _k, _v = _line.split('=', 1)
                    os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "local_business_portal_super_secret_key_2026")
    JWT_SECRET = os.getenv("JWT_SECRET", "local_business_jwt_secret_token_key_2026")
    
    # Primary: PostgreSQL. Default/Fallback: SQLite for zero-setup execution
    # Example PostgreSQL URL: postgresql+psycopg2://postgres:password@localhost:5432/local_promo_db
    DATABASE_URL = os.getenv("DATABASE_URL")
    if not DATABASE_URL:
        # Default to local sqlite file in backend directory
        base_dir = os.path.abspath(os.path.dirname(__file__))
        DATABASE_URL = f"sqlite:///{os.path.join(base_dir, 'local_promo_v3.db')}"
    elif DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)

    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Google Maps Platform API Key (server-side only, never exposed to client)
    GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
    
    # Default viewport center for browsing catalog when GPS is not yet active
    DEFAULT_LATITUDE = 12.9260
    DEFAULT_LONGITUDE = 77.5450

import os
import sys

# Ensure repository root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from backend.config import Config
from backend.database import init_db
from backend.auth import auth_bp
from backend.api import (
    businesses_bp,
    offers_bp,
    reviews_bp,
    recommendations_bp,
    analytics_bp,
    admin_bp,
    maps_bp
)

FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend', 'dist'))

def create_app():
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)

    # Enable CORS for all routes and localhost frontends
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    # Initialize database tables and auto-seed on fresh cloud deployments
    with app.app_context():
        init_db()
        if os.getenv("AUTO_SEED", "true").lower() == "true":
            from backend.database import SessionLocal
            from backend.models import User
            db = SessionLocal()
            try:
                has_users = db.query(User).first() is not None
            finally:
                SessionLocal.remove()
            if not has_users:
                from backend.seed_data import seed_database
                seed_database()

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(businesses_bp)
    app.register_blueprint(offers_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(recommendations_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(maps_bp)

    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            "status": "healthy",
            "service": "BizConnect — Local Commerce and Market Analytics Portal API",
            "version": "1.0.0",
            "database": "PostgreSQL (compatible / configured with SQLite fallback)"
        }), 200

    # Serve built React frontend (enables single-origin sharing & tunnels)
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        if path.startswith('api/') or path == 'api':
            return jsonify({"error": "Resource not found"}), 404
        if os.path.isdir(FRONTEND_DIST):
            target = os.path.join(FRONTEND_DIST, path)
            if path and os.path.isfile(target):
                return send_from_directory(FRONTEND_DIST, path)
            index_file = os.path.join(FRONTEND_DIST, 'index.html')
            if os.path.isfile(index_file):
                return send_from_directory(FRONTEND_DIST, 'index.html')
        return jsonify({"error": "Frontend build not found. Run npm run build in frontend/."}), 404

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({"error": "Internal server error"}), 500

    return app

if __name__ == '__main__':
    app = create_app()
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    print(f"Starting Local Business Portal API on http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=debug)

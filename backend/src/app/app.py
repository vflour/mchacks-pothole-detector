"""
Flask Application Factory

This module creates and configures the Flask application.
"""

from flask import Flask
from flask_cors import CORS


def create_app(config=None):
    """
    Create and configure the Flask application.
    
    Args:
        config: Optional configuration dictionary
        
    Returns:
        Configured Flask application instance
    """
    app = Flask(__name__)
    
    # Default configuration
    app.config.update(
        SECRET_KEY='dev-secret-key-change-in-production',
        MAX_CONTENT_LENGTH=16 * 1024 * 1024,  # 16MB max file size
        JSON_SORT_KEYS=False,
    )
    
    # Apply custom configuration if provided
    if config:
        app.config.update(config)
    
    # Enable CORS
    CORS(app)
    
    # Register blueprints
    from .routes import api_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Health check endpoint
    @app.route('/health')
    def health():
        return {'status': 'healthy'}, 200
    
    @app.route('/')
    def index():
        return {
            'message': 'Pothole Detector API',
            'version': '1.0.0',
            'endpoints': {
                'health': '/health',
                'api': '/api',
                'upload': '/api/upload',
                'images': '/api/images'
            }
        }, 200
    
    return app

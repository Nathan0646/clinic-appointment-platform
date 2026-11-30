# app/__init__.py
from flask import Flask
from flask_cors import CORS

def create_app():
    app = Flask(__name__)
    CORS(app)  # Allow cross-origin requests for the frontend

    # Register blueprints
    from app.routes import appointments
    app.register_blueprint(appointments.bp)

    @app.route('/health')
    def health():
        return {"status": "healthy"}

    return app
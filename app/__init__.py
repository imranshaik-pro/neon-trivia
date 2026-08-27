"""
NEONTRIVIA Flask Application Factory
"""
import os
from flask import Flask
from dotenv import load_dotenv
from app.database import init_db

# Load environment variables
load_dotenv()

def create_app():
    """Create and configure Flask application"""
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['ADMIN_KEY'] = os.getenv('ADMIN_KEY', 'admin123')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///instance/neon_trivia.db'
    app.config['JSON_SORT_KEYS'] = False
    
    # Create instance folder if it doesn't exist
    instance_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance')
    if not os.path.exists(instance_path):
        os.makedirs(instance_path, exist_ok=True)
    
    # Initialize database
    init_db()
    
    # Register routes
    from app import routes
    app.register_blueprint(routes.bp)
    
    return app

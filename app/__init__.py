from flask import Flask, send_from_directory  # ← add send_from_directory here
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from config import Config

db = SQLAlchemy()
jwt = JWTManager()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    jwt.init_app(app)

    from app.routes.auth import auth_bp
    from app.routes.users import users_bp
    from app.routes.records import records_bp
    from app.routes.dashboard import dashboard_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(records_bp, url_prefix='/api/records')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')

    # ← ADD THIS
    @app.route('/')
    def index():
        return send_from_directory('static', 'index.html')

    with app.app_context():
        db.create_all()
        from app.services.seed import seed_admin
        seed_admin()

    return app
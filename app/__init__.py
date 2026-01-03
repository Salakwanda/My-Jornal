import os
from flask import Flask
from .extensions import db, login_manager
from .config import Config


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    # ensure the instance folder exists
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)

    # Initialize migrations
    from .extensions import migrate
    migrate.init_app(app, db)

    # Register blueprints
    from .auth import auth_bp
    from .trades import trades_bp
    from .main import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(trades_bp)
    app.register_blueprint(main_bp)

    # Register CLI commands
    from .commands import register_commands
    register_commands(app)

    # Create DB if not exists
    with app.app_context():
        db.create_all()

    return app

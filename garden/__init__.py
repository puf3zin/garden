# garden/__init__.py

import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
# NOVO: Importa o LoginManager
from flask_login import LoginManager

db = SQLAlchemy()
# NOVO: Cria uma instância do LoginManager
login_manager = LoginManager()
# NOVO: Define a rota para onde os usuários não logados serão redirecionados.
login_manager.login_view = 'auth.login'


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    
    basedir = os.path.abspath(os.path.dirname(__file__))
    
    app.config.from_mapping(
        SECRET_KEY='dev',
        SQLALCHEMY_DATABASE_URI='sqlite:///' + os.path.join(basedir, '..', 'garden.db'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    db.init_app(app)
    # NOVO: Associa o login_manager à nossa aplicação
    login_manager.init_app(app)

    from .routes.main import main as main_blueprint
    from .routes.auth import auth as auth_blueprint
    from .routes.config import config as config_blueprint
    
    app.register_blueprint(main_blueprint)
    app.register_blueprint(auth_blueprint)
    app.register_blueprint(config_blueprint)
    
    from . import models

    # NOVO: Define a função que o Flask-Login usará para recarregar um usuário a partir do ID na sessão.
    @login_manager.user_loader
    def load_user(user_id):
        return models.User.query.get(int(user_id))

    return app
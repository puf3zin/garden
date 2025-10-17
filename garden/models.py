# garden/models.py

import enum
from . import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
# NOVO: import para lidar com datas e horas
from datetime import datetime

class GoalPeriod(enum.Enum):
    DAILY = 'Diário'
    WEEKLY = 'Semanal'
    MONTHLY = 'Mensal'

class User(UserMixin, db.Model):
    # ... (código do User sem alterações)
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    categories = db.relationship('Category', backref='owner', lazy=True, cascade="all, delete-orphan")
    # NOVO: Relação com os logs de atividade
    logs = db.relationship('ActivityLog', backref='user', lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.email}>'


class Category(db.Model):
    # ... (código da Category sem alterações)
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    activity_types = db.relationship('ActivityType', backref='category', lazy=True, cascade="all, delete-orphan")
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    def __repr__(self):
        return f'<Category {self.name}>'


class ActivityType(db.Model):
    # ... (código do ActivityType sem alterações)
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    
    def __repr__(self):
        return f'<ActivityType {self.name}>'


# --- NOVO MODELO ABAIXO ---

class ActivityLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # default=datetime.utcnow armazena automaticamente a data e hora de criação.
    start_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    duration_minutes = db.Column(db.Integer, nullable=False)
    
    # Chaves estrangeiras para ligar o log ao usuário, categoria e tipo de atividade
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    activity_type_id = db.Column(db.Integer, db.ForeignKey('activity_type.id'), nullable=False)

    category = db.relationship('Category')
    activity_type = db.relationship('ActivityType')

    def __repr__(self):
        return f'<ActivityLog {self.id} for user {self.user_id}>'


class Goal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    period = db.Column(db.Enum(GoalPeriod), nullable=False)
    target_hours = db.Column(db.Integer, nullable=False)
    
    # Chaves estrangeiras
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    # Uma meta pode ser para uma categoria inteira ou para uma atividade específica,
    # por isso activity_type_id pode ser nulo.
    activity_type_id = db.Column(db.Integer, db.ForeignKey('activity_type.id'), nullable=True)

    # Relações para fácil acesso
    user = db.relationship('User')
    category = db.relationship('Category')
    activity_type = db.relationship('ActivityType')

    def __repr__(self):
        return f'<Goal {self.id} for user {self.user_id}>'
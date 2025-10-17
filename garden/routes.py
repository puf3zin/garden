# garden/routes.py

from datetime import date, datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
# NOVOS imports do Flask-Login
from flask_login import login_user, logout_user, current_user, login_required
from .models import Category, ActivityType, User, ActivityLog, Goal, GoalPeriod
from . import db
# NOVO import dos nossos formulários
from .forms import LoginForm, RegistrationForm
from sqlalchemy.orm import joinedload

main = Blueprint('main', __name__)


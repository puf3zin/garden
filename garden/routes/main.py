from flask import Blueprint, render_template, redirect, url_for, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy.orm import joinedload
from datetime import date, datetime, timedelta
from ..models import Category, ActivityLog, Goal, GoalPeriod
from .. import db

main = Blueprint('main', __name__)

@main.route('/')
def index():
    # Agora a página principal para usuários logados é o dashboard
    if current_user.is_authenticated:
        return redirect(url_for('main.timer'))
    return render_template('index.html')

@main.route('/timer')
@login_required
def timer():
    # 1. Buscamos os objetos do banco de dados como antes.
    categories_from_db = Category.query.filter_by(owner=current_user).options(
        joinedload(Category.activity_types)
    ).order_by(Category.name).all()
    
    # 2. A MUDANÇA ESTÁ AQUI: Convertemos a lista de objetos em uma lista de dicionários.
    categories_for_js = []
    for category in categories_from_db:
        cat_dict = {
            'id': category.id,
            'name': category.name,
            'activity_types': [
                {'id': act.id, 'name': act.name} for act in category.activity_types
            ]
        }
        categories_for_js.append(cat_dict)
    
    # 3. Passamos a lista de dicionários (que é 'JSON serializable') para o template.
    return render_template('timer.html', categories_json=categories_for_js)

@main.route('/log_session', methods=['POST'])
@login_required
def log_session():
    data = request.get_json()
    if not data:
        return jsonify({'status': 'error', 'message': 'Nenhum dado recebido.'}), 400

    category_id = data.get('category_id')
    activity_type_id = data.get('activity_type_id')
    duration_minutes = data.get('duration_minutes')

    # Validação do lado do servidor
    if not all([category_id, activity_type_id, duration_minutes]):
        return jsonify({'status': 'error', 'message': 'Dados incompletos.'}), 400
    
    # Validação de posse: garante que a categoria pertence ao usuário logado
    category = Category.query.filter_by(id=category_id, user_id=current_user.id).first()
    if not category:
        return jsonify({'status': 'error', 'message': 'Categoria inválida ou não pertence ao usuário.'}), 403

    try:
        log = ActivityLog(
            duration_minutes=duration_minutes,
            user_id=current_user.id,
            category_id=category_id,
            activity_type_id=activity_type_id
        )
        db.session.add(log)
        db.session.commit()
        return jsonify({'status': 'success', 'message': 'Sessão salva com sucesso.'}), 201
    except Exception as e:
        db.session.rollback()
        # Em um app real, você logaria o erro 'e' para depuração
        return jsonify({'status': 'error', 'message': 'Falha ao salvar no banco de dados.'}), 500

@main.route('/history')
@login_required
def history():
    """Exibe o histórico de atividades do usuário."""
    # Buscamos os logs do usuário logado.
    # Usamos joinedload para carregar os dados de Categoria e Tipo de Atividade
    # na mesma query, o que é muito mais eficiente (evita o problema "N+1").
    # Ordenamos por start_time descendente para mostrar os mais recentes primeiro.
    logs = ActivityLog.query.options(
        db.joinedload(ActivityLog.category),
        db.joinedload(ActivityLog.activity_type)
    ).filter_by(user_id=current_user.id).order_by(ActivityLog.start_time.desc()).all()
    
    return render_template('history.html', logs=logs)

@main.route('/dashboard')
@login_required
def dashboard():
    # 1. Obter os limites de tempo para cada período
    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())
    start_of_month = today.replace(day=1)
    
    # Converte para datetime para comparar com o banco de dados
    start_of_today_dt = datetime.combine(today, datetime.min.time())
    start_of_week_dt = datetime.combine(start_of_week, datetime.min.time())
    start_of_month_dt = datetime.combine(start_of_month, datetime.min.time())
    
    # 2. Buscar todas as metas do usuário
    user_goals = Goal.query.filter_by(user_id=current_user.id).options(
        db.joinedload(Goal.category),
        db.joinedload(Goal.activity_type)
    ).all()
    
    progress_data = []
    
    # 3. Para cada meta, calcular o progresso
    for goal in user_goals:
        # Define o período de tempo para a consulta
        if goal.period == GoalPeriod.DAILY:
            start_date = start_of_today_dt
        elif goal.period == GoalPeriod.WEEKLY:
            start_date = start_of_week_dt
        else: # MONTHLY
            start_date = start_of_month_dt
            
        # Constrói a consulta para somar os minutos logados
        query = db.session.query(db.func.sum(ActivityLog.duration_minutes)).filter(
            ActivityLog.user_id == current_user.id,
            ActivityLog.start_time >= start_date,
            ActivityLog.category_id == goal.category_id
        )
        
        # Adiciona filtro de atividade específica, se houver
        if goal.activity_type_id:
            query = query.filter(ActivityLog.activity_type_id == goal.activity_type_id)
            
        # Executa a consulta
        total_minutes_logged = query.scalar() or 0
        
        # Calcula a porcentagem
        logged_hours = total_minutes_logged / 60.0
        target_hours = goal.target_hours
        
        progress_percentage = (logged_hours / target_hours) * 100 if target_hours > 0 else 0
        
        progress_data.append({
            'goal': goal,
            'logged_hours': logged_hours,
            'progress_percentage': min(progress_percentage, 100) # Limita a 100% para a barra visual
        })
        
    return render_template('dashboard.html', progress_data=progress_data)

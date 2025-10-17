from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user, login_required
from sqlalchemy.orm import joinedload
from ..models import Category, ActivityType, Goal, GoalPeriod
from .. import db

config = Blueprint('config', __name__)

@config.route('/categories', methods=['GET', 'POST'])
@login_required # <-- SÓ USUÁRIOS LOGADOS PODEM ACESSAR
def manage_categories():
    if request.method == 'POST':
        # ... (lógica de adicionar categoria, sem mudanças)
        category_name = request.form.get('name')
        if not category_name:
            flash('O nome da categoria não pode estar vazio!', 'error')
        else:
            # IMPORTANTE: Associamos a nova categoria ao usuário logado
            new_category = Category(name=category_name, owner=current_user)
            db.session.add(new_category)
            # ... (resto da lógica try/except)
            try:
                db.session.commit()
                flash('Categoria adicionada com sucesso!', 'success')
            except Exception as e:
                db.session.rollback()
                flash('Erro ao adicionar categoria. O nome já existe?', 'error')
        return redirect(url_for('config.manage_categories'))

    # IMPORTANTE: Agora buscamos apenas as categorias do usuário logado
    all_categories = Category.query.filter_by(owner=current_user).order_by(Category.name).all()
    return render_template('categories.html', categories=all_categories)

# Adicione @login_required em todas as outras rotas que precisam de proteção
@config.route('/category/<int:category_id>/delete', methods=['POST'])
@login_required
def delete_category(category_id):
    # IMPORTANTE: Precisamos garantir que o usuário só pode deletar suas próprias categorias
    category_to_delete = Category.query.get_or_404(category_id)
    if category_to_delete.owner != current_user:
        flash('Operação não permitida.', 'error')
        return redirect(url_for('config.manage_categories'))
    # ... (resto da lógica de delete)
    try:
        db.session.delete(category_to_delete)
        db.session.commit()
        flash('Categoria removida com sucesso.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Erro ao remover a categoria.', 'error')
    return redirect(url_for('config.manage_categories'))


@config.route('/category/<int:category_id>/activities', methods=['GET', 'POST'])
@login_required
def manage_activity_types(category_id):
    category = Category.query.get_or_404(category_id)
    if category.owner != current_user:
        flash('Operação não permitida.', 'error')
        return redirect(url_for('config.manage_categories'))
    # ... (resto da lógica sem mudanças)
    if request.method == 'POST':
        activity_name = request.form.get('name')
        if not activity_name:
            flash('O nome do tipo de atividade não pode ser vazio!', 'error')
        else:
            new_activity_type = ActivityType(name=activity_name, category=category)
            db.session.add(new_activity_type)
            try:
                db.session.commit()
                flash('Tipo de Atividade adicionado com sucesso!', 'success')
            except Exception as e:
                db.session.rollback()
                flash('Erro ao adicionar o tipo de atividade.', 'error')
        return redirect(url_for('config.manage_activity_types', category_id=category.id))
    return render_template('activity_types.html', category=category)

@config.route('/activity_type/<int:activity_type_id>/delete', methods=['POST'])
@login_required
def delete_activity_type(activity_type_id):
    activity_to_delete = ActivityType.query.get_or_404(activity_type_id)
    if activity_to_delete.category.owner != current_user:
        flash('Operação não permitida.', 'error')
        return redirect(url_for('config.manage_categories'))
    # ... (resto da lógica sem mudanças)
    category_id = activity_to_delete.category_id
    try:
        db.session.delete(activity_to_delete)
        db.session.commit()
        flash('Tipo de atividade removido com sucesso.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Erro ao remover o tipo de atividade.', 'error')
    return redirect(url_for('config.manage_activity_types', category_id=category_id))

@config.route('/goals', methods=['GET', 'POST'])
@login_required
def goals():
    # Buscamos as categorias do usuário para preencher o formulário
    categories_from_db = Category.query.filter_by(owner=current_user).options(
        db.joinedload(Category.activity_types)
    ).order_by(Category.name).all()

    if request.method == 'POST':
        # Lógica para criar uma nova meta
        period = request.form.get('period')
        target_hours = request.form.get('target_hours')
        category_id = request.form.get('category_id')
        activity_type_id = request.form.get('activity_type_id')

        if not all([period, target_hours, category_id]):
            flash('Período, horas e categoria são obrigatórios.', 'error')
        else:
            new_goal = Goal(
                period=GoalPeriod[period], # Converte a string do form para o Enum
                target_hours=int(target_hours),
                user_id=current_user.id,
                category_id=int(category_id),
                # Se activity_type_id for uma string vazia, salva como None
                activity_type_id=int(activity_type_id) if activity_type_id else None
            )
            db.session.add(new_goal)
            db.session.commit()
            flash('Meta criada com sucesso!', 'success')
        return redirect(url_for('config.goals'))

    # Lógica para exibir a página
    user_goals = Goal.query.filter_by(user_id=current_user.id).all()
    
    # Convertemos os dados das categorias para JSON para o JavaScript do formulário
    categories_for_js = [{'id': cat.id, 'name': cat.name, 'activity_types': [{'id': act.id, 'name': act.name} for act in cat.activity_types]} for cat in categories_from_db]
    
    return render_template('goals.html', goals=user_goals, categories=categories_from_db, categories_json=categories_for_js, goal_periods=GoalPeriod)


@config.route('/goal/<int:goal_id>/delete', methods=['POST'])
@login_required
def delete_goal(goal_id):
    goal_to_delete = Goal.query.get_or_404(goal_id)
    if goal_to_delete.user_id != current_user.id:
        flash('Operação não permitida.', 'error')
        return redirect(url_for('config.goals'))
    
    db.session.delete(goal_to_delete)
    db.session.commit()
    flash('Meta removida com sucesso.', 'success')
    return redirect(url_for('config.goals'))
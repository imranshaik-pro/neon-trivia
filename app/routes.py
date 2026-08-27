"""
NEONTRIVIA Flask Routes and API Endpoints
"""
from flask import Blueprint, render_template, request, jsonify, session, current_app
from app.database import (
    get_user_by_contact, create_user, get_all_questions, get_question_by_id,
    create_attempt, record_answer, complete_attempt, get_attempt_by_id,
    get_leaderboard, get_stats, export_users_csv, get_user_by_id,
    get_attempt_answers
)
from app.models import User, Quiz, Referral, Response

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    """Render landing page"""
    return render_template('index.html')

@bp.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok'}), 200

@bp.route('/stats')
def stats():
    """Get platform statistics"""
    try:
        data = get_stats()
        return jsonify({
            'status': 'success',
            'data': data
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': 'Failed to retrieve statistics'
        }), 500

@bp.route('/leaderboard')
def leaderboard():
    """Get leaderboard"""
    try:
        limit = request.args.get('limit', 50, type=int)
        if limit > 1000:
            limit = 1000
        
        leaderboard_data = get_leaderboard(limit)
        
        # Format response
        formatted = []
        for idx, user in enumerate(leaderboard_data, 1):
            formatted.append({
                'rank': idx,
                'name': user['full_name'],
                'city': user['city'],
                'score': user['best_score'] or 0,
                'attempts': user['attempts']
            })
        
        if not formatted:
            return jsonify({
                'status': 'success',
                'data': [],
                'message': 'No completed attempts yet. Be the first.'
            }), 200
        
        return jsonify({
            'status': 'success',
            'data': formatted
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': 'Failed to retrieve leaderboard'
        }), 500

@bp.route('/register', methods=['POST'])
def register():
    """Register new user"""
    try:
        data = request.get_json() or {}
        
        # Validate input
        errors = User.validate_registration(data)
        if errors:
            return Response.validation_error(errors, 400)
        
        contact = data.get('contact', '').strip()
        referred_by = data.get('referred_by', '').strip() or None
        
        # Check duplicate
        if get_user_by_contact(contact):
            return Response.error('This contact is already registered', status_code=409)
        
        # Validate referral code if provided
        if referred_by and not Referral.validate_referral_code(referred_by):
            return Response.error('Invalid referral code', status_code=400)
        
        # Create user
        user = create_user(
            full_name=data.get('full_name', '').strip(),
            contact=contact,
            age=int(data.get('age', 0)),
            city=data.get('city', '').strip(),
            referred_by=referred_by
        )
        
        if not user:
            return Response.error('Registration failed', status_code=400)
        
        # Store in session
        session['user_id'] = user['id']
        session['user_name'] = user['full_name']
        session.permanent = True
        
        return Response.success({
            'user_id': user['id'],
            'full_name': user['full_name'],
            'referral_code': user['referral_code'],
            'referral_link': f"/?ref={user['referral_code']}"
        }, 'Registration successful', 201)
    
    except Exception as e:
        return Response.error('Registration failed', status_code=500)

@bp.route('/me')
def get_me():
    """Get current user data"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return Response.error('Not authenticated', status_code=401)
        
        user = get_user_by_id(user_id)
        if not user:
            session.clear()
            return Response.error('User not found', status_code=404)
        
        return Response.success({
            'id': user['id'],
            'full_name': user['full_name'],
            'contact': user['contact'],
            'age': user['age'],
            'city': user['city'],
            'referral_code': user['referral_code']
        }), 200
    except Exception as e:
        return Response.error('Failed to retrieve user', status_code=500)

@bp.route('/quiz/start', methods=['POST'])
def quiz_start():
    """Start a new quiz attempt"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return Response.error('Not authenticated', status_code=401)
        
        user = get_user_by_id(user_id)
        if not user:
            return Response.error('User not found', status_code=404)
        
        attempt_id = create_attempt(user_id)
        
        return Response.success({
            'attempt_id': attempt_id,
            'config': Quiz.get_quiz_config()
        }, 'Quiz started', 201)
    except Exception as e:
        return Response.error('Failed to start quiz', status_code=500)

@bp.route('/quiz/question')
def quiz_question():
    """Get current quiz question"""
    try:
        attempt_id = request.args.get('attempt_id', type=int)
        question_number = request.args.get('question', type=int, default=1)
        
        if not attempt_id or question_number < 1 or question_number > 10:
            return Response.error('Invalid parameters', status_code=400)
        
        attempt = get_attempt_by_id(attempt_id)
        if not attempt:
            return Response.error('Attempt not found', status_code=404)
        
        user_id = session.get('user_id')
        if user_id != attempt['user_id']:
            return Response.error('Unauthorized', status_code=401)
        
        if attempt['completed']:
            return Response.error('This attempt is already completed', status_code=400)
        
        question = get_question_by_id(question_number)
        if not question:
            return Response.error('Question not found', status_code=404)
        
        # Don't expose correct answer
        return Response.success({
            'question_number': question_number,
            'total_questions': Quiz.TOTAL_QUESTIONS,
            'question': question['question'],
            'options': {
                'A': question['a'],
                'B': question['b'],
                'C': question['c'],
                'D': question['d']
            },
            'time_per_question': Quiz.TIME_PER_QUESTION,
            'config': Quiz.get_quiz_config()
        }), 200
    except Exception as e:
        return Response.error('Failed to retrieve question', status_code=500)

@bp.route('/quiz/answer', methods=['POST'])
def quiz_answer():
    """Submit an answer"""
    try:
        data = request.get_json() or {}
        attempt_id = data.get('attempt_id', type=int) if isinstance(data.get('attempt_id'), int) else None
        question_id = data.get('question_id', type=int) if isinstance(data.get('question_id'), int) else None
        selected = (data.get('selected') or '').strip().upper()
        
        if not attempt_id or not question_id or not selected or selected not in ['A', 'B', 'C', 'D']:
            return Response.error('Invalid parameters', status_code=400)
        
        attempt = get_attempt_by_id(attempt_id)
        if not attempt:
            return Response.error('Attempt not found', status_code=404)
        
        user_id = session.get('user_id')
        if user_id != attempt['user_id']:
            return Response.error('Unauthorized', status_code=401)
        
        if attempt['completed']:
            return Response.error('This attempt is already completed', status_code=400)
        
        # Check if answer already submitted
        existing_answers = get_attempt_answers(attempt_id)
        for answer in existing_answers:
            if answer['question_id'] == question_id:
                return Response.error('Answer already submitted for this question', status_code=400)
        
        question = get_question_by_id(question_id)
        if not question:
            return Response.error('Question not found', status_code=404)
        
        if not record_answer(attempt_id, question_id, selected):
            return Response.error('Failed to record answer', status_code=500)
        
        is_correct = selected == question['correct'].upper()
        points = Quiz.POINTS_PER_QUESTION if is_correct else 0
        
        return Response.success({
            'correct': is_correct,
            'points': points,
            'correct_answer': question['correct']
        }, 'Answer recorded', 201)
    except Exception as e:
        return Response.error('Failed to submit answer', status_code=500)

@bp.route('/quiz/finish', methods=['POST'])
def quiz_finish():
    """Complete quiz attempt"""
    try:
        data = request.get_json() or {}
        attempt_id = data.get('attempt_id')
        
        if not attempt_id:
            return Response.error('Invalid parameters', status_code=400)
        
        try:
            attempt_id = int(attempt_id)
        except (ValueError, TypeError):
            return Response.error('Invalid parameters', status_code=400)
        
        attempt = get_attempt_by_id(attempt_id)
        if not attempt:
            return Response.error('Attempt not found', status_code=404)
        
        user_id = session.get('user_id')
        if user_id != attempt['user_id']:
            return Response.error('Unauthorized', status_code=401)
        
        if attempt['completed']:
            return Response.error('This attempt is already completed', status_code=400)
        
        complete_attempt(attempt_id)
        
        updated_attempt = get_attempt_by_id(attempt_id)
        
        return Response.success({
            'score': updated_attempt['score'],
            'total': updated_attempt['total'],
            'completed': True
        }, 'Quiz completed', 200)
    except Exception as e:
        return Response.error('Failed to complete quiz', status_code=500)

@bp.route('/admin')
def admin_dashboard():
    """Admin dashboard"""
    admin_key = request.args.get('key', '')
    expected_key = current_app.config.get('ADMIN_KEY')
    
    if admin_key != expected_key or not admin_key:
        return render_template('admin.html', authenticated=False)
    
    return render_template('admin.html', authenticated=True)

@bp.route('/admin/data')
def admin_data():
    """Get admin dashboard data"""
    try:
        admin_key = request.args.get('key', '')
        expected_key = current_app.config.get('ADMIN_KEY')
        
        if admin_key != expected_key or not admin_key:
            return Response.error('Unauthorized', status_code=401)
        
        stats = get_stats()
        leaderboard = get_leaderboard(1000)
        
        users_data = []
        for user in leaderboard:
            users_data.append({
                'id': user['id'],
                'full_name': user['full_name'],
                'contact': user['full_name'],
                'age': user['age'],
                'city': user['city'],
                'referral_code': user['referral_code'],
                'referred_by': user['referred_by'],
                'created_at': user['created_at'],
                'best_score': user['best_score'] or 0
            })
        
        return Response.success({
            'stats': stats,
            'users': users_data
        }), 200
    except Exception as e:
        return Response.error('Failed to retrieve admin data', status_code=500)

@bp.route('/admin/export.csv')
def admin_export_csv():
    """Export users to CSV"""
    try:
        admin_key = request.args.get('key', '')
        expected_key = current_app.config.get('ADMIN_KEY')
        
        if admin_key != expected_key or not admin_key:
            return Response.error('Unauthorized', status_code=401)
        
        csv_data = export_users_csv()
        
        return csv_data, 200, {
            'Content-Disposition': 'attachment; filename=neon_trivia_users.csv',
            'Content-Type': 'text/csv'
        }
    except Exception as e:
        return Response.error('Failed to export CSV', status_code=500)

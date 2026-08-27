"""
NEONTRIVIA Database Management
SQLite3 database with automatic initialization
"""
import sqlite3
import os
from datetime import datetime
import string
import random

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance', 'neon_trivia.db')

def get_db_connection():
    """Get SQLite database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with schema"""
    if os.path.exists(DB_PATH):
        return
    
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        contact TEXT NOT NULL UNIQUE,
        age INTEGER NOT NULL,
        city TEXT NOT NULL,
        referral_code TEXT NOT NULL UNIQUE,
        referred_by TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create questions table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT NOT NULL,
        a TEXT NOT NULL,
        b TEXT NOT NULL,
        c TEXT NOT NULL,
        d TEXT NOT NULL,
        correct TEXT NOT NULL,
        points INTEGER DEFAULT 100
    )
    ''')
    
    # Create attempts table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        score INTEGER DEFAULT 0,
        total INTEGER DEFAULT 1000,
        completed INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    ''')
    
    # Create answers table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        attempt_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        selected TEXT NOT NULL,
        correct INTEGER DEFAULT 0,
        points INTEGER DEFAULT 0,
        FOREIGN KEY (attempt_id) REFERENCES attempts(id),
        FOREIGN KEY (question_id) REFERENCES questions(id)
    )
    ''')
    
    # Create referrals table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS referrals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        referrer_id INTEGER NOT NULL,
        referred_id INTEGER NOT NULL,
        code TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(referrer_id, referred_id),
        FOREIGN KEY (referrer_id) REFERENCES users(id),
        FOREIGN KEY (referred_id) REFERENCES users(id)
    )
    ''')
    
    # Insert quiz questions
    questions = [
        {
            'question': 'Which Indian city is known as the Silicon Valley of India?',
            'a': 'Hyderabad',
            'b': 'Bengaluru',
            'c': 'Pune',
            'd': 'Chennai',
            'correct': 'B'
        },
        {
            'question': 'Which planet is known as the Red Planet?',
            'a': 'Venus',
            'b': 'Jupiter',
            'c': 'Mars',
            'd': 'Mercury',
            'correct': 'C'
        },
        {
            'question': 'Who wrote India\'s national anthem?',
            'a': 'Rabindranath Tagore',
            'b': 'Bankim Chandra Chattopadhyay',
            'c': 'Sarojini Naidu',
            'd': 'Subhas Chandra Bose',
            'correct': 'A'
        },
        {
            'question': 'What is the capital of Telangana?',
            'a': 'Vijayawada',
            'b': 'Warangal',
            'c': 'Hyderabad',
            'd': 'Visakhapatnam',
            'correct': 'C'
        },
        {
            'question': 'Which technology structures web pages?',
            'a': 'HTML',
            'b': 'SQL',
            'c': 'Python',
            'd': 'Git',
            'correct': 'A'
        },
        {
            'question': 'How many states are there in India as of 2026?',
            'a': '26',
            'b': '28',
            'c': '29',
            'd': '30',
            'correct': 'B'
        },
        {
            'question': 'Which ocean lies south of India?',
            'a': 'Atlantic Ocean',
            'b': 'Pacific Ocean',
            'c': 'Indian Ocean',
            'd': 'Arctic Ocean',
            'correct': 'C'
        },
        {
            'question': 'Which company develops Android?',
            'a': 'Google',
            'b': 'IBM',
            'c': 'Oracle',
            'd': 'Adobe',
            'correct': 'A'
        },
        {
            'question': 'What does CPU stand for?',
            'a': 'Central Processing Unit',
            'b': 'Computer Power Utility',
            'c': 'Core Program Unit',
            'd': 'Central Program Utility',
            'correct': 'A'
        },
        {
            'question': 'Which Indian festival is known as the festival of lights?',
            'a': 'Holi',
            'b': 'Diwali',
            'c': 'Onam',
            'd': 'Pongal',
            'correct': 'B'
        }
    ]
    
    for q in questions:
        cursor.execute('''
        INSERT INTO questions (question, a, b, c, d, correct, points)
        VALUES (?, ?, ?, ?, ?, ?, 100)
        ''', (q['question'], q['a'], q['b'], q['c'], q['d'], q['correct']))
    
    conn.commit()
    conn.close()

def generate_referral_code():
    """Generate unique 8-character referral code"""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choice(chars) for _ in range(8))

def get_user_by_id(user_id):
    """Get user by ID"""
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return dict(user) if user else None

def get_user_by_contact(contact):
    """Get user by contact (email/phone)"""
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE contact = ?', (contact,)).fetchone()
    conn.close()
    return dict(user) if user else None

def create_user(full_name, contact, age, city, referred_by=None):
    """Create new user with referral code"""
    if get_user_by_contact(contact):
        return None
    
    referral_code = generate_referral_code()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
    INSERT INTO users (full_name, contact, age, city, referral_code, referred_by)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', (full_name, contact, age, city, referral_code, referred_by))
    
    user_id = cursor.lastrowid
    
    # Create referral record if referred by someone
    if referred_by:
        try:
            referrer = conn.execute(
                'SELECT id FROM users WHERE referral_code = ?',
                (referred_by,)
            ).fetchone()
            
            if referrer:
                cursor.execute('''
                INSERT INTO referrals (referrer_id, referred_id, code)
                VALUES (?, ?, ?)
                ''', (referrer['id'], user_id, referred_by))
        except:
            pass
    
    conn.commit()
    conn.close()
    
    return get_user_by_id(user_id)

def get_all_questions():
    """Get all quiz questions"""
    conn = get_db_connection()
    questions = conn.execute('SELECT * FROM questions ORDER BY id').fetchall()
    conn.close()
    return [dict(q) for q in questions]

def get_question_by_id(question_id):
    """Get question by ID"""
    conn = get_db_connection()
    question = conn.execute('SELECT * FROM questions WHERE id = ?', (question_id,)).fetchone()
    conn.close()
    return dict(question) if question else None

def create_attempt(user_id):
    """Create new quiz attempt"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO attempts (user_id, score, total, completed)
    VALUES (?, 0, 1000, 0)
    ''', (user_id,))
    attempt_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return attempt_id

def get_attempt_by_id(attempt_id):
    """Get attempt by ID"""
    conn = get_db_connection()
    attempt = conn.execute('SELECT * FROM attempts WHERE id = ?', (attempt_id,)).fetchone()
    conn.close()
    return dict(attempt) if attempt else None

def record_answer(attempt_id, question_id, selected):
    """Record user's answer"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    question = get_question_by_id(question_id)
    if not question:
        conn.close()
        return False
    
    is_correct = 1 if selected.upper() == question['correct'].upper() else 0
    points = 100 if is_correct else 0
    
    cursor.execute('''
    INSERT INTO answers (attempt_id, question_id, selected, correct, points)
    VALUES (?, ?, ?, ?, ?)
    ''', (attempt_id, question_id, selected, is_correct, points))
    
    conn.commit()
    conn.close()
    return True

def get_attempt_answers(attempt_id):
    """Get all answers for an attempt"""
    conn = get_db_connection()
    answers = conn.execute(
        'SELECT * FROM answers WHERE attempt_id = ?',
        (attempt_id,)
    ).fetchall()
    conn.close()
    return [dict(a) for a in answers]

def complete_attempt(attempt_id):
    """Mark attempt as completed and calculate score"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    answers = conn.execute(
        'SELECT SUM(points) as total_score FROM answers WHERE attempt_id = ?',
        (attempt_id,)
    ).fetchone()
    
    score = answers['total_score'] or 0
    
    cursor.execute('''
    UPDATE attempts SET score = ?, completed = 1 WHERE id = ?
    ''', (score, attempt_id))
    
    conn.commit()
    conn.close()

def get_user_attempts(user_id):
    """Get all attempts for a user"""
    conn = get_db_connection()
    attempts = conn.execute(
        'SELECT * FROM attempts WHERE user_id = ? ORDER BY created_at DESC',
        (user_id,)
    ).fetchall()
    conn.close()
    return [dict(a) for a in attempts]

def get_leaderboard(limit=50):
    """Get top users by score"""
    conn = get_db_connection()
    leaderboard = conn.execute('''
    SELECT 
        u.id,
        u.full_name,
        u.city,
        MAX(a.score) as best_score,
        COUNT(CASE WHEN a.completed = 1 THEN 1 END) as attempts
    FROM users u
    LEFT JOIN attempts a ON u.id = a.user_id AND a.completed = 1
    GROUP BY u.id
    ORDER BY best_score DESC, u.created_at ASC
    LIMIT ?
    ''', (limit,)).fetchall()
    conn.close()
    return [dict(row) for row in leaderboard]

def get_stats():
    """Get platform statistics"""
    conn = get_db_connection()
    
    total_users = conn.execute('SELECT COUNT(*) as count FROM users').fetchone()['count']
    completed_attempts = conn.execute('SELECT COUNT(*) as count FROM attempts WHERE completed = 1').fetchone()['count']
    total_referrals = conn.execute('SELECT COUNT(*) as count FROM referrals').fetchone()['count']
    
    conn.close()
    
    return {
        'total_users': total_users,
        'completed_attempts': completed_attempts,
        'total_referrals': total_referrals
    }

def export_users_csv():
    """Export all users to CSV format"""
    conn = get_db_connection()
    users = conn.execute('''
    SELECT 
        id,
        full_name,
        contact,
        age,
        city,
        referral_code,
        referred_by,
        created_at
    FROM users
    ORDER BY created_at DESC
    ''').fetchall()
    conn.close()
    
    csv_lines = ['ID,Full Name,Contact,Age,City,Referral Code,Referred By,Created At']
    for user in users:
        line = f'{user["id"]},"{user["full_name"]}",{user["contact"]},{user["age"]},"{user["city"]}",{user["referral_code"]},{user["referred_by"] or ""},"{user["created_at"]}"'
        csv_lines.append(line)
    
    return '\n'.join(csv_lines)

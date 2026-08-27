"""
NEONTRIVIA Data Models and Validation
"""
import re
from datetime import datetime

class User:
    """User model with validation"""
    
    @staticmethod
    def validate_registration(data):
        """Validate registration form data"""
        errors = []
        
        # Full name validation
        full_name = (data.get('full_name') or '').strip()
        if not full_name:
            errors.append('Full name is required')
        elif len(full_name) < 2:
            errors.append('Full name must be at least 2 characters')
        elif len(full_name) > 100:
            errors.append('Full name must be less than 100 characters')
        
        # Contact validation
        contact = (data.get('contact') or '').strip()
        if not contact:
            errors.append('Mobile or email is required')
        elif not User.is_valid_contact(contact):
            errors.append('Invalid mobile number or email address')
        
        # Age validation
        try:
            age = int(data.get('age', 0))
            if age < 18:
                errors.append('You must be 18 or older')
            elif age > 120:
                errors.append('Please enter a valid age')
        except (ValueError, TypeError):
            errors.append('Age must be a valid number')
        
        # City validation
        city = (data.get('city') or '').strip()
        if not city:
            errors.append('City is required')
        elif len(city) < 2:
            errors.append('City name is too short')
        elif len(city) > 50:
            errors.append('City name is too long')
        
        # Terms validation
        terms = data.get('terms')
        if not terms:
            errors.append('You must agree to the prototype terms')
        
        return errors
    
    @staticmethod
    def is_valid_contact(contact):
        """Validate phone number or email"""
        contact = contact.strip()
        
        # Email validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if re.match(email_pattern, contact):
            return True
        
        # Phone number validation (10 digits)
        phone_pattern = r'^\d{10}$'
        if re.match(phone_pattern, contact):
            return True
        
        return False


class Quiz:
    """Quiz model and logic"""
    
    TOTAL_QUESTIONS = 10
    TIME_PER_QUESTION = 20  # seconds
    POINTS_PER_QUESTION = 100
    MAX_SCORE = TOTAL_QUESTIONS * POINTS_PER_QUESTION
    
    @staticmethod
    def get_quiz_config():
        """Get quiz configuration"""
        return {
            'total_questions': Quiz.TOTAL_QUESTIONS,
            'time_per_question': Quiz.TIME_PER_QUESTION,
            'points_per_question': Quiz.POINTS_PER_QUESTION,
            'max_score': Quiz.MAX_SCORE
        }


class Referral:
    """Referral system model"""
    
    @staticmethod
    def validate_referral_code(code):
        """Validate referral code format"""
        if not code:
            return False
        if len(code) != 8:
            return False
        if not code.isalnum():
            return False
        return True


class Response:
    """API Response helper"""
    
    @staticmethod
    def success(data=None, message='Success', status_code=200):
        """Create success response"""
        return {
            'status': 'success',
            'message': message,
            'data': data
        }, status_code
    
    @staticmethod
    def error(message='Error', errors=None, status_code=400):
        """Create error response"""
        return {
            'status': 'error',
            'message': message,
            'errors': errors or []
        }, status_code
    
    @staticmethod
    def validation_error(errors, status_code=400):
        """Create validation error response"""
        return {
            'status': 'error',
            'message': 'Validation failed',
            'errors': errors
        }, status_code

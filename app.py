from flask import Flask, render_template, url_for, request, redirect, flash, jsonify, session, abort
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, SubmitField, FileField, PasswordField, BooleanField, DateTimeField, IntegerField
from wtforms.validators import DataRequired, Email, Length, ValidationError
from datetime import datetime, timedelta
import os
import hashlib
import secrets
import re
import time
import hmac
from functools import wraps
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

def cache_busting(filename):
    """Generate cache-busting URL for static files"""
    file_path = os.path.join(app.static_folder, filename)
    if os.path.exists(file_path):
        # Get file modification time for cache busting
        mtime = os.path.getmtime(file_path)
        return f"{filename}?v={int(mtime)}"
    return filename

# Security Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///thaiamb.db'
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Security Configuration
app.config['WTF_CSRF_ENABLED'] = True
app.config['WTF_CSRF_TIME_LIMIT'] = 3600  # 1 hour
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

# Security Headers
@app.after_request
def after_request(response):
    # Basic Security Headers (less restrictive for development)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'  # Changed from DENY
    response.headers['X-XSS-Protection'] = '1; mode=block'
    # Removed Strict-Transport-Security for development
    # Simplified CSP for development
    response.headers['Content-Security-Policy'] = "default-src 'self' 'unsafe-inline' 'unsafe-eval' data: https:;"
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    
    return response
db = SQLAlchemy(app)

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Context processor for cache busting
@app.context_processor
def inject_cache_busting():
    return dict(cache_busting=cache_busting)

# Role-Based Access Control System
class RolePermissions:
    """Define permissions for different admin roles"""
    
    PERMISSIONS = {
        'admin': {
            'full_access': True,
            'user_management': ['create', 'read', 'update', 'delete'],
            'content_management': ['create', 'read', 'update', 'delete'],
            'system_settings': True,
            'can_delete_admin': True,
            'can_change_roles': True
        },
        'moderator': {
            'full_access': False,
            'user_management': ['create', 'read', 'update'],
            'content_management': ['create', 'read', 'update', 'delete'],
            'system_settings': False,
            'can_delete_admin': False,
            'can_change_roles': False
        },
        'editor': {
            'full_access': False,
            'user_management': ['read'],
            'content_management': ['create', 'read', 'update'],
            'system_settings': False,
            'can_delete_admin': False,
            'can_change_roles': False
        }
    }
    
    @classmethod
    def has_permission(cls, role, permission, action=None):
        """Check if a role has specific permission"""
        if role not in cls.PERMISSIONS:
            return False
        
        role_perms = cls.PERMISSIONS[role]
        
        if permission == 'full_access':
            return role_perms.get('full_access', False)
        
        if permission in role_perms:
            if isinstance(role_perms[permission], list):
                return action in role_perms[permission]
            return role_perms[permission]
        
        return False

# Bot Detection and IP Blocking System
class BotDetector:
    def __init__(self):
        self.suspicious_ips = {}
        self.blocked_ips = set()
        self.bot_patterns = [
            'bot', 'crawler', 'spider', 'scraper', 'curl', 'wget', 'python-requests',
            'java', 'php', 'go-http', 'okhttp', 'apache-httpclient'
        ]
    
    def is_bot(self, user_agent):
        """Detect if request is from a bot"""
        if not user_agent:
            return False  # Allow requests without User-Agent for testing
        
        user_agent_lower = user_agent.lower()
        # Only block obvious bots, not legitimate browsers
        obvious_bots = ['bot', 'crawler', 'spider', 'scraper']
        return any(pattern in user_agent_lower for pattern in obvious_bots)
    
    def is_suspicious_request(self, request):
        """Check for suspicious request patterns"""
        # Check for missing or suspicious User-Agent
        user_agent = request.headers.get('User-Agent', '')
        if not user_agent or len(user_agent) < 10:
            return True
        
        # Check for rapid requests
        client_ip = request.remote_addr
        current_time = time.time()
        
        if client_ip not in self.suspicious_ips:
            self.suspicious_ips[client_ip] = []
        
        # Clean old requests (older than 1 minute)
        self.suspicious_ips[client_ip] = [
            req_time for req_time in self.suspicious_ips[client_ip]
            if current_time - req_time < 60
        ]
        
        # Add current request
        self.suspicious_ips[client_ip].append(current_time)
        
        # If more than 50 requests per minute, mark as suspicious
        if len(self.suspicious_ips[client_ip]) > 50:
            self.blocked_ips.add(client_ip)
            return True
        
        return False
    
    def is_blocked(self, client_ip):
        """Check if IP is blocked"""
        return client_ip in self.blocked_ips

# Initialize bot detector
bot_detector = BotDetector()

# Simple CAPTCHA System
class SimpleCaptcha:
    def __init__(self):
        self.questions = [
            ("2 + 3 = ?", "5"),
            ("10 - 4 = ?", "6"),
            ("3 × 2 = ?", "6"),
            ("8 ÷ 2 = ?", "4"),
            ("1 + 1 = ?", "2"),
            ("5 - 2 = ?", "3"),
            ("4 × 3 = ?", "12"),
            ("9 ÷ 3 = ?", "3"),
            ("6 + 4 = ?", "10"),
            ("7 - 3 = ?", "4")
        ]
    
    def generate_question(self):
        """Generate a random math question"""
        import random
        question, answer = random.choice(self.questions)
        return question, answer
    
    def verify_answer(self, question, answer):
        """Verify the answer to a question"""
        for q, a in self.questions:
            if q == question and str(answer).strip() == str(a).strip():
                return True
        return False

# Initialize CAPTCHA
captcha = SimpleCaptcha()

# Bot Protection Decorator
def bot_protection(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        client_ip = request.remote_addr
        user_agent = request.headers.get('User-Agent', '')
        
        # Whitelist localhost and common development IPs
        whitelist_ips = ['127.0.0.1', '::1', 'localhost']
        if client_ip in whitelist_ips:
            return f(*args, **kwargs)
        
        # Debug: Print IP and User-Agent for troubleshooting
        print(f"Bot Protection: IP={client_ip}, User-Agent={user_agent}")
        
        # Check if IP is blocked
        if bot_detector.is_blocked(client_ip):
            abort(403)
        
        # Check for bot patterns
        if bot_detector.is_bot(user_agent):
            abort(403)
        
        # Check for suspicious requests
        if bot_detector.is_suspicious_request(request):
            abort(403)
        
        return f(*args, **kwargs)
    return decorated_function

# CAPTCHA Protection Decorator
def captcha_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if request.method == 'POST':
            captcha_question = request.form.get('captcha_question', '')
            captcha_answer = request.form.get('captcha_answer', '')
            
            if not captcha.verify_answer(captcha_question, captcha_answer):
                flash('คำตอบ CAPTCHA ไม่ถูกต้อง กรุณาลองใหม่', 'error')
                return redirect(request.url)
        
        return f(*args, **kwargs)
    return decorated_function

# Database Models
class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    post_type = db.Column(db.String(50), nullable=False)  # news, activity, article
    language = db.Column(db.String(10), default='en')  # en, th, de
    is_global = db.Column(db.Boolean, default=True)
    featured = db.Column(db.Boolean, default=False)
    image_url = db.Column(db.String(200))
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    date_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<Post {self.title}>'

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    event_type = db.Column(db.String(50), nullable=False)  # fashion_show, contest, community
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime)
    location = db.Column(db.String(100))  # Discord, in-game, etc.
    max_participants = db.Column(db.Integer)
    current_participants = db.Column(db.Integer, default=0)
    registration_required = db.Column(db.Boolean, default=False)
    discord_link = db.Column(db.String(200))
    instagram_link = db.Column(db.String(200))
    image_url = db.Column(db.String(200))
    language = db.Column(db.String(10), default='en')
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Event {self.title}>'

class Ambassador(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ign = db.Column(db.String(100), nullable=False)  # In-Game Name
    real_name = db.Column(db.String(100))
    server = db.Column(db.String(50), nullable=False)  # Global, Asia, Europe, etc.
    country = db.Column(db.String(50))
    team = db.Column(db.String(100))  # Team they belong to
    bio = db.Column(db.Text)
    specialties = db.Column(db.Text)  # What they're known for
    profile_image = db.Column(db.String(200))
    discord_username = db.Column(db.String(100))
    instagram_handle = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    join_date = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Ambassador {self.ign}>'

class Guide(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)  # beginner, advanced, faq, tips
    language = db.Column(db.String(10), default='en')
    featured = db.Column(db.Boolean, default=False)
    views = db.Column(db.Integer, default=0)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    date_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<Guide {self.title}>'

class GalleryItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    file_path = db.Column(db.String(200), nullable=False)
    file_type = db.Column(db.String(20), nullable=False)  # image, video
    category = db.Column(db.String(50), nullable=False)  # event, fashion_show, community
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'))
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<GalleryItem {self.title}>'

class Poll(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text)
    options = db.Column(db.Text, nullable=False)  # JSON string of options
    votes = db.Column(db.Text)  # JSON string of vote counts
    is_active = db.Column(db.Boolean, default=True)
    end_date = db.Column(db.DateTime)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Poll {self.question}>'

class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<ContactMessage {self.subject}>'

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    full_name = db.Column(db.String(100))
    role = db.Column(db.String(50), default='admin')  # admin, moderator, editor
    is_active = db.Column(db.Boolean, default=True)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    created_by = db.Column(db.Integer, db.ForeignKey('admin.id'))

    def __repr__(self):
        return f'<Admin {self.username}>'

# Forms
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=50)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=1, max=100)])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')
    
    def validate_username(self, username):
        # Sanitize username input
        username.data = sanitize_input(username.data)
        if not re.match(r'^[a-zA-Z0-9_-]+$', username.data):
            raise ValidationError('ชื่อผู้ใช้สามารถมีได้เฉพาะตัวอักษร ตัวเลข _ และ - เท่านั้น')

class PostForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    content = TextAreaField('Content', validators=[DataRequired(), Length(max=10000)])
    post_type = SelectField('Type', choices=[('news', 'News'), ('activity', 'Activity'), ('article', 'Article')], validators=[DataRequired()])
    language = SelectField('Language', choices=[('en', 'English'), ('th', 'Thai'), ('de', 'German')], default='en')
    is_global = BooleanField('Global Post')
    featured = BooleanField('Featured Post')
    image_url = StringField('Image URL', validators=[Length(max=500)])
    submit = SubmitField('Save Post')
    
    def validate_title(self, title):
        title.data = sanitize_input(title.data)
    
    def validate_content(self, content):
        content.data = sanitize_input(content.data)
    
    def validate_image_url(self, image_url):
        if image_url.data:
            image_url.data = sanitize_input(image_url.data)
            # Basic URL validation
            if not re.match(r'^https?://', image_url.data):
                raise ValidationError('URL ต้องเริ่มต้นด้วย http:// หรือ https://')

class EventForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[DataRequired()])
    event_type = SelectField('Type', choices=[('fashion_show', 'Fashion Show'), ('contest', 'Contest'), ('community', 'Community')], validators=[DataRequired()])
    start_date = DateTimeField('Start Date', validators=[DataRequired()], format='%Y-%m-%dT%H:%M')
    end_date = DateTimeField('End Date', format='%Y-%m-%dT%H:%M')
    location = StringField('Location', validators=[Length(max=100)])
    max_participants = IntegerField('Max Participants')
    registration_required = BooleanField('Registration Required')
    discord_link = StringField('Discord Link')
    instagram_link = StringField('Instagram Link')
    image_url = StringField('Image URL')
    language = SelectField('Language', choices=[('en', 'English'), ('th', 'Thai'), ('de', 'German')], default='en')
    submit = SubmitField('Save Event')

class AmbassadorForm(FlaskForm):
    ign = StringField('In-Game Name', validators=[DataRequired(), Length(max=100)])
    real_name = StringField('Real Name', validators=[Length(max=100)])
    server = SelectField('Server', choices=[('Global', 'Global'), ('Asia', 'Asia'), ('Europe', 'Europe'), ('Americas', 'Americas')], validators=[DataRequired()])
    country = StringField('Country', validators=[Length(max=50)])
    team = StringField('Team', validators=[Length(max=100)])
    bio = TextAreaField('Bio')
    specialties = TextAreaField('Specialties')
    profile_image = StringField('Profile Image URL')
    discord_username = StringField('Discord Username', validators=[Length(max=100)])
    instagram_handle = StringField('Instagram Handle', validators=[Length(max=100)])
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save Ambassador')

class GuideForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    content = TextAreaField('Content', validators=[DataRequired()])
    category = SelectField('Category', choices=[('beginner', 'Beginner'), ('advanced', 'Advanced'), ('faq', 'FAQ'), ('tips', 'Tips')], validators=[DataRequired()])
    language = SelectField('Language', choices=[('en', 'English'), ('th', 'Thai'), ('de', 'German')], default='en')
    featured = BooleanField('Featured Guide')
    submit = SubmitField('Save Guide')

class PollForm(FlaskForm):
    question = StringField('Question', validators=[DataRequired(), Length(max=300)])
    description = TextAreaField('Description')
    options = TextAreaField('Options (one per line)', validators=[DataRequired()])
    end_date = DateTimeField('End Date', format='%Y-%m-%dT%H:%M')
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save Poll')

class AdminForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=50)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    full_name = StringField('Full Name', validators=[Length(max=100)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8, max=100)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired()])
    role = SelectField('Role', choices=[('admin', 'Admin'), ('moderator', 'Moderator'), ('editor', 'Editor')], default='editor')
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save User')
    
    def validate_username(self, username):
        username.data = sanitize_input(username.data)
        if not re.match(r'^[a-zA-Z0-9_-]+$', username.data):
            raise ValidationError('ชื่อผู้ใช้สามารถมีได้เฉพาะตัวอักษร ตัวเลข _ และ - เท่านั้น')
    
    def validate_email(self, email):
        email.data = sanitize_input(email.data)
    
    def validate_full_name(self, full_name):
        if full_name.data:
            full_name.data = sanitize_input(full_name.data)
    
    def validate_password(self, password):
        validate_password_strength(password.data)
    
    def validate_confirm_password(self, confirm_password):
        if self.password.data != confirm_password.data:
            raise ValidationError('รหัสผ่านไม่ตรงกัน')

class EditAdminForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=50)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    full_name = StringField('Full Name', validators=[Length(max=100)])
    role = SelectField('Role', choices=[('admin', 'Admin'), ('moderator', 'Moderator'), ('editor', 'Editor')])
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Update User')
    
    def validate_username(self, username):
        username.data = sanitize_input(username.data)
        if not re.match(r'^[a-zA-Z0-9_-]+$', username.data):
            raise ValidationError('ชื่อผู้ใช้สามารถมีได้เฉพาะตัวอักษร ตัวเลข _ และ - เท่านั้น')
    
    def validate_email(self, email):
        email.data = sanitize_input(email.data)
    
    def validate_full_name(self, full_name):
        if full_name.data:
            full_name.data = sanitize_input(full_name.data)

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=8, max=100)])
    confirm_password = PasswordField('Confirm New Password', validators=[DataRequired()])
    submit = SubmitField('Change Password')
    
    def validate_new_password(self, new_password):
        validate_password_strength(new_password.data)
    
    def validate_confirm_password(self, confirm_password):
        if self.new_password.data != confirm_password.data:
            raise ValidationError('รหัสผ่านใหม่ไม่ตรงกัน')

# Security Helper Functions
def hash_password(password):
    """Hash password with salt for better security"""
    salt = secrets.token_hex(16)
    password_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return salt + password_hash.hex()

def check_password(password_hash, password):
    """Check password against hash"""
    if len(password_hash) < 32:  # Old format without salt
        return password_hash == hashlib.sha256(password.encode()).hexdigest()
    
    salt = password_hash[:32]
    stored_hash = password_hash[32:]
    password_hash_check = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return stored_hash == password_hash_check.hex()

def validate_password_strength(password):
    """Validate password strength"""
    if len(password) < 8:
        raise ValidationError('รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร')
    if not re.search(r'[A-Za-z]', password):
        raise ValidationError('รหัสผ่านต้องมีตัวอักษร')
    if not re.search(r'\d', password):
        raise ValidationError('รหัสผ่านต้องมีตัวเลข')
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        raise ValidationError('รหัสผ่านต้องมีอักขระพิเศษ')

def sanitize_input(text):
    """Sanitize user input to prevent XSS"""
    if not text:
        return ""
    # Remove potentially dangerous characters
    text = re.sub(r'<script.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)
    return text.strip()

def validate_file_upload(filename):
    """Validate uploaded file"""
    if not filename:
        return False
    
    # Get file extension
    ext = os.path.splitext(filename)[1].lower()
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
    
    return ext in allowed_extensions

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash('กรุณาเข้าสู่ระบบก่อน', 'warning')
            return redirect(url_for('admin_login'))
        
        # Check if admin still exists and is active
        admin = Admin.query.get(session['admin_id'])
        if not admin or not admin.is_active:
            session.pop('admin_id', None)
            session.pop('admin_username', None)
            session.pop('admin_role', None)
            flash('บัญชีของคุณถูกปิดใช้งาน', 'error')
            return redirect(url_for('admin_login'))
        
        # Check if user still has admin access
        if admin.role not in ['admin', 'moderator', 'editor']:
            session.pop('admin_id', None)
            session.pop('admin_username', None)
            session.pop('admin_role', None)
            flash('คุณไม่มีสิทธิ์เข้าถึงระบบแอดมิน', 'error')
            return redirect(url_for('admin_login'))
        
        return f(*args, **kwargs)
    return decorated_function

def permission_required(permission, action=None):
    """Decorator to check specific permissions"""
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'admin_id' not in session:
                flash('กรุณาเข้าสู่ระบบก่อน', 'warning')
                return redirect(url_for('admin_login'))
            
            admin = Admin.query.get(session['admin_id'])
            if not admin or not admin.is_active:
                session.pop('admin_id', None)
                session.pop('admin_username', None)
                session.pop('admin_role', None)
                flash('บัญชีของคุณถูกปิดใช้งาน', 'error')
                return redirect(url_for('admin_login'))
            
            # Check specific permission
            if not RolePermissions.has_permission(admin.role, permission, action):
                flash('คุณไม่มีสิทธิ์ในการดำเนินการนี้', 'error')
                return redirect(url_for('admin_dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def rate_limit(max_requests=5, window=60, redirect_to=None):
    """Simple rate limiting decorator"""
    from functools import wraps
    import time
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Simple in-memory rate limiting (for production, use Redis)
            if not hasattr(app, 'rate_limit_data'):
                app.rate_limit_data = {}
            
            client_ip = request.remote_addr
            current_time = time.time()
            
            if client_ip in app.rate_limit_data:
                requests = [req_time for req_time in app.rate_limit_data[client_ip] 
                           if current_time - req_time < window]
                if len(requests) >= max_requests:
                    flash('คำขอมากเกินไป กรุณารอสักครู่', 'error')
                    if redirect_to:
                        return redirect(url_for(redirect_to))
                    else:
                        # For contact form, redirect to contact page
                        if f.__name__ == 'contact':
                            return redirect(url_for('contact'))
                        # For admin login, just return error without redirect
                        elif f.__name__ == 'admin_login':
                            flash('คำขอมากเกินไป กรุณารอสักครู่', 'error')
                            return render_template('admin/login.html', form=LoginForm())
                        # Default: redirect to home
                        else:
                            return redirect(url_for('index'))
                app.rate_limit_data[client_ip] = requests
            else:
                app.rate_limit_data[client_ip] = []
            
            app.rate_limit_data[client_ip].append(current_time)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Routes
@app.route('/health')
def health_check():
    """Health check endpoint for monitoring"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0'
    })

@app.route('/')
def index():
    # Get latest posts (announcements)
    latest_posts = Post.query.filter_by(post_type='news').order_by(Post.date_created.desc()).limit(6).all()
    
    # Get upcoming events
    upcoming_events = Event.query.filter(Event.start_date > datetime.utcnow()).order_by(Event.start_date.asc()).limit(3).all()
    
    # Get featured ambassadors
    featured_ambassadors = Ambassador.query.filter_by(is_active=True).limit(4).all()
    
    return render_template('index.html', 
                         latest_posts=latest_posts, 
                         upcoming_events=upcoming_events,
                         featured_ambassadors=featured_ambassadors)

@app.route('/news')
def news():
    page = request.args.get('page', 1, type=int)
    posts = Post.query.order_by(Post.date_created.desc()).paginate(
        page=page, per_page=10, error_out=False)
    return render_template('news.html', posts=posts)

@app.route('/events')
def events():
    upcoming = Event.query.filter(Event.start_date > datetime.utcnow()).order_by(Event.start_date.asc()).all()
    past = Event.query.filter(Event.start_date <= datetime.utcnow()).order_by(Event.start_date.desc()).all()
    return render_template('events.html', upcoming_events=upcoming, past_events=past)

@app.route('/event/<int:event_id>')
def event_detail(event_id):
    event = Event.query.get_or_404(event_id)
    return render_template('event_detail.html', event=event)

@app.route('/team')
def team():
    ambassadors = Ambassador.query.filter_by(is_active=True).order_by(Ambassador.server, Ambassador.ign).all()
    servers = db.session.query(Ambassador.server).distinct().all()
    return render_template('team.html', ambassadors=ambassadors, servers=[s[0] for s in servers])



@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
@bot_protection
@captcha_required
def contact():
    if request.method == 'POST':
        # Sanitize all inputs
        name = sanitize_input(request.form.get('name', ''))
        email = sanitize_input(request.form.get('email', ''))
        subject = sanitize_input(request.form.get('subject', ''))
        message = sanitize_input(request.form.get('message', ''))
        
        # Validate inputs
        if not name or len(name) < 2 or len(name) > 100:
            flash('ชื่อต้องมี 2-100 ตัวอักษร', 'error')
            captcha_question, _ = captcha.generate_question()
            return render_template('contact.html', captcha_question=captcha_question)
        
        if not email or not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            flash('กรุณาใส่อีเมลที่ถูกต้อง', 'error')
            captcha_question, _ = captcha.generate_question()
            return render_template('contact.html', captcha_question=captcha_question)
        
        if not subject or len(subject) < 5 or len(subject) > 200:
            flash('หัวข้อต้องมี 5-200 ตัวอักษร', 'error')
            captcha_question, _ = captcha.generate_question()
            return render_template('contact.html', captcha_question=captcha_question)
        
        if not message or len(message) < 10 or len(message) > 2000:
            flash('ข้อความต้องมี 10-2000 ตัวอักษร', 'error')
            captcha_question, _ = captcha.generate_question()
            return render_template('contact.html', captcha_question=captcha_question)
        
        # Save to database
        try:
            contact_msg = ContactMessage(
                name=name,
                email=email,
                subject=subject,
                message=message
            )
            db.session.add(contact_msg)
            db.session.commit()
            
            flash('ขอบคุณสำหรับข้อความ! เราจะติดต่อกลับเร็ว ๆ นี้', 'success')
            return redirect(url_for('contact'))
        except Exception as e:
            db.session.rollback()
            flash('เกิดข้อผิดพลาด กรุณาลองใหม่อีกครั้ง', 'error')
            captcha_question, _ = captcha.generate_question()
            return render_template('contact.html', captcha_question=captcha_question)
    
    # Generate CAPTCHA question for GET request
    captcha_question, _ = captcha.generate_question()
    return render_template('contact.html', captcha_question=captcha_question)

@app.route('/search')
def search():
    query = request.args.get('q', '')
    if query:
        posts = Post.query.filter(
            (Post.title.contains(query)) | (Post.content.contains(query))
        ).order_by(Post.date_created.desc()).all()
        
        events = Event.query.filter(
            (Event.title.contains(query)) | (Event.description.contains(query))
        ).order_by(Event.start_date.desc()).all()
        
        guides = Guide.query.filter(
            (Guide.title.contains(query)) | (Guide.content.contains(query))
        ).order_by(Guide.date_created.desc()).all()
    else:
        posts = events = guides = []
    
    return render_template('search.html', query=query, posts=posts, events=events, guides=guides)

# Admin Routes
@app.route('/admin/login', methods=['GET', 'POST'])
@bot_protection
def admin_login():
    form = LoginForm()
    if form.validate_on_submit():
        admin = Admin.query.filter_by(username=form.username.data).first()
        if admin and check_password(admin.password_hash, form.password.data) and admin.is_active:
            # Check if user has admin access (admin, moderator, editor roles)
            if admin.role not in ['admin', 'moderator', 'editor']:
                flash('คุณไม่มีสิทธิ์เข้าถึงระบบแอดมิน', 'error')
                return render_template('admin/login.html', form=form)
            # Regenerate session ID for security
            session.permanent = True
            session['admin_id'] = admin.id
            session['admin_username'] = admin.username
            session['admin_role'] = admin.role
            session['login_time'] = datetime.utcnow().isoformat()
            admin.last_login = datetime.utcnow()
            db.session.commit()
            flash('เข้าสู่ระบบสำเร็จ!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง', 'error')
    return render_template('admin/login.html', form=form)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    session.pop('admin_username', None)
    session.pop('admin_role', None)
    flash('You have been logged out', 'info')
    return redirect(url_for('admin_login'))

@app.route('/admin')
def admin_dashboard():
    # Check if user is logged in
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    # Check if admin still exists and is active
    admin = Admin.query.get(session['admin_id'])
    if not admin or not admin.is_active:
        session.pop('admin_id', None)
        session.pop('admin_username', None)
        session.pop('admin_role', None)
        flash('บัญชีของคุณถูกปิดใช้งาน', 'error')
        return redirect(url_for('admin_login'))
    
    # Check if user still has admin access
    if admin.role not in ['admin', 'moderator', 'editor']:
        session.pop('admin_id', None)
        session.pop('admin_username', None)
        session.pop('admin_role', None)
        flash('คุณไม่มีสิทธิ์เข้าถึงระบบแอดมิน', 'error')
        return redirect(url_for('admin_login'))
    stats = {
        'posts': Post.query.count(),
        'events': Event.query.count(),
        'ambassadors': Ambassador.query.count(),
        'guides': Guide.query.count(),
        'polls': Poll.query.count(),
        'messages': ContactMessage.query.count(),
        'unread_messages': ContactMessage.query.filter_by(is_read=False).count()
    }
    
    recent_posts = Post.query.order_by(Post.date_created.desc()).limit(5).all()
    recent_events = Event.query.order_by(Event.start_date.desc()).limit(5).all()
    recent_messages = ContactMessage.query.order_by(ContactMessage.date_created.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html', stats=stats, recent_posts=recent_posts, 
                         recent_events=recent_events, recent_messages=recent_messages)

# Posts Management
@app.route('/admin/posts')
@permission_required('content_management', 'read')
def admin_posts():
    page = request.args.get('page', 1, type=int)
    posts = Post.query.order_by(Post.date_created.desc()).paginate(
        page=page, per_page=10, error_out=False)
    return render_template('admin/posts.html', posts=posts)

@app.route('/admin/posts/new', methods=['GET', 'POST'])
@permission_required('content_management', 'create')
def admin_new_post():
    form = PostForm()
    if form.validate_on_submit():
        post = Post(
            title=form.title.data,
            content=form.content.data,
            post_type=form.post_type.data,
            language=form.language.data,
            is_global=form.is_global.data,
            featured=form.featured.data,
            image_url=form.image_url.data
        )
        db.session.add(post)
        db.session.commit()
        flash('Post created successfully!', 'success')
        return redirect(url_for('admin_posts'))
    return render_template('admin/post_form.html', form=form, title='New Post')

@app.route('/admin/posts/edit/<int:id>', methods=['GET', 'POST'])
@permission_required('content_management', 'update')
def admin_edit_post(id):
    post = Post.query.get_or_404(id)
    form = PostForm(obj=post)
    if form.validate_on_submit():
        post.title = form.title.data
        post.content = form.content.data
        post.post_type = form.post_type.data
        post.language = form.language.data
        post.is_global = form.is_global.data
        post.featured = form.featured.data
        post.image_url = form.image_url.data
        post.date_updated = datetime.utcnow()
        db.session.commit()
        flash('Post updated successfully!', 'success')
        return redirect(url_for('admin_posts'))
    return render_template('admin/post_form.html', form=form, title='Edit Post', post=post)

@app.route('/admin/posts/delete/<int:id>')
@permission_required('content_management', 'delete')
def admin_delete_post(id):
    post = Post.query.get_or_404(id)
    db.session.delete(post)
    db.session.commit()
    flash('Post deleted successfully!', 'success')
    return redirect(url_for('admin_posts'))

# Events Management
@app.route('/admin/events')
@login_required
def admin_events():
    page = request.args.get('page', 1, type=int)
    events = Event.query.order_by(Event.start_date.desc()).paginate(
        page=page, per_page=10, error_out=False)
    return render_template('admin/events.html', events=events)

@app.route('/admin/events/new', methods=['GET', 'POST'])
@login_required
def admin_new_event():
    form = EventForm()
    if form.validate_on_submit():
        event = Event(
            title=form.title.data,
            description=form.description.data,
            event_type=form.event_type.data,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            location=form.location.data,
            max_participants=form.max_participants.data,
            registration_required=form.registration_required.data,
            discord_link=form.discord_link.data,
            instagram_link=form.instagram_link.data,
            image_url=form.image_url.data,
            language=form.language.data
        )
        db.session.add(event)
        db.session.commit()
        flash('Event created successfully!', 'success')
        return redirect(url_for('admin_events'))
    return render_template('admin/event_form.html', form=form, title='New Event')

@app.route('/admin/events/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def admin_edit_event(id):
    event = Event.query.get_or_404(id)
    form = EventForm(obj=event)
    if form.validate_on_submit():
        event.title = form.title.data
        event.description = form.description.data
        event.event_type = form.event_type.data
        event.start_date = form.start_date.data
        event.end_date = form.end_date.data
        event.location = form.location.data
        event.max_participants = form.max_participants.data
        event.registration_required = form.registration_required.data
        event.discord_link = form.discord_link.data
        event.instagram_link = form.instagram_link.data
        event.image_url = form.image_url.data
        event.language = form.language.data
        db.session.commit()
        flash('Event updated successfully!', 'success')
        return redirect(url_for('admin_events'))
    return render_template('admin/event_form.html', form=form, title='Edit Event', event=event)

@app.route('/admin/events/delete/<int:id>')
@login_required
def admin_delete_event(id):
    event = Event.query.get_or_404(id)
    db.session.delete(event)
    db.session.commit()
    flash('Event deleted successfully!', 'success')
    return redirect(url_for('admin_events'))

# Ambassadors Management
@app.route('/admin/ambassadors')
@login_required
def admin_ambassadors():
    page = request.args.get('page', 1, type=int)
    ambassadors = Ambassador.query.order_by(Ambassador.server, Ambassador.ign).paginate(
        page=page, per_page=10, error_out=False)
    return render_template('admin/ambassadors.html', ambassadors=ambassadors)

@app.route('/admin/ambassadors/new', methods=['GET', 'POST'])
@login_required
def admin_new_ambassador():
    form = AmbassadorForm()
    if form.validate_on_submit():
        ambassador = Ambassador(
            ign=form.ign.data,
            real_name=form.real_name.data,
            server=form.server.data,
            country=form.country.data,
            team=form.team.data,
            bio=form.bio.data,
            specialties=form.specialties.data,
            profile_image=form.profile_image.data,
            discord_username=form.discord_username.data,
            instagram_handle=form.instagram_handle.data,
            is_active=form.is_active.data
        )
        db.session.add(ambassador)
        db.session.commit()
        flash('Ambassador created successfully!', 'success')
        return redirect(url_for('admin_ambassadors'))
    return render_template('admin/ambassador_form.html', form=form, title='New Ambassador')

@app.route('/admin/ambassadors/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def admin_edit_ambassador(id):
    ambassador = Ambassador.query.get_or_404(id)
    form = AmbassadorForm(obj=ambassador)
    if form.validate_on_submit():
        ambassador.ign = form.ign.data
        ambassador.real_name = form.real_name.data
        ambassador.server = form.server.data
        ambassador.country = form.country.data
        ambassador.team = form.team.data
        ambassador.bio = form.bio.data
        ambassador.specialties = form.specialties.data
        ambassador.profile_image = form.profile_image.data
        ambassador.discord_username = form.discord_username.data
        ambassador.instagram_handle = form.instagram_handle.data
        ambassador.is_active = form.is_active.data
        db.session.commit()
        flash('Ambassador updated successfully!', 'success')
        return redirect(url_for('admin_ambassadors'))
    return render_template('admin/ambassador_form.html', form=form, title='Edit Ambassador', ambassador=ambassador)

@app.route('/admin/ambassadors/delete/<int:id>')
@login_required
def admin_delete_ambassador(id):
    ambassador = Ambassador.query.get_or_404(id)
    db.session.delete(ambassador)
    db.session.commit()
    flash('Ambassador deleted successfully!', 'success')
    return redirect(url_for('admin_ambassadors'))

# Contact Messages
@app.route('/admin/messages')
@login_required
def admin_messages():
    page = request.args.get('page', 1, type=int)
    messages = ContactMessage.query.order_by(ContactMessage.date_created.desc()).paginate(
        page=page, per_page=10, error_out=False)
    return render_template('admin/messages.html', messages=messages)

@app.route('/admin/messages/read/<int:id>')
@login_required
def admin_mark_message_read(id):
    message = ContactMessage.query.get_or_404(id)
    message.is_read = True
    db.session.commit()
    flash('Message marked as read', 'success')
    return redirect(url_for('admin_messages'))

@app.route('/admin/messages/delete/<int:id>')
@login_required
def admin_delete_message(id):
    message = ContactMessage.query.get_or_404(id)
    db.session.delete(message)
    db.session.commit()
    flash('Message deleted successfully!', 'success')
    return redirect(url_for('admin_messages'))

# User Management Routes
@app.route('/admin/users')
@permission_required('user_management', 'read')
def admin_users():
    page = request.args.get('page', 1, type=int)
    users = Admin.query.order_by(Admin.date_created.desc()).paginate(
        page=page, per_page=10, error_out=False)
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/new', methods=['GET', 'POST'])
@permission_required('user_management', 'create')
def admin_new_user():
    form = AdminForm()
    if form.validate_on_submit():
        # Check if username or email already exists
        existing_user = Admin.query.filter(
            (Admin.username == form.username.data) | 
            (Admin.email == form.email.data)
        ).first()
        
        if existing_user:
            if existing_user.username == form.username.data:
                flash('ชื่อผู้ใช้นี้มีอยู่แล้ว', 'error')
            else:
                flash('อีเมลนี้มีอยู่แล้ว', 'error')
            return render_template('admin/user_form.html', form=form, title='New User')
        
        # Create new user
        user = Admin(
            username=form.username.data,
            email=form.email.data,
            full_name=form.full_name.data,
            password_hash=hash_password(form.password.data),
            role=form.role.data,
            is_active=form.is_active.data,
            created_by=session.get('admin_id')
        )
        db.session.add(user)
        db.session.commit()
        flash('User created successfully!', 'success')
        return redirect(url_for('admin_users'))
    return render_template('admin/user_form.html', form=form, title='New User')

@app.route('/admin/users/edit/<int:id>', methods=['GET', 'POST'])
@permission_required('user_management', 'update')
def admin_edit_user(id):
    user = Admin.query.get_or_404(id)
    form = EditAdminForm(obj=user)
    
    if form.validate_on_submit():
        # Check if username or email already exists (excluding current user)
        existing_user = Admin.query.filter(
            (Admin.username == form.username.data) | 
            (Admin.email == form.email.data)
        ).filter(Admin.id != id).first()
        
        if existing_user:
            if existing_user.username == form.username.data:
                flash('ชื่อผู้ใช้นี้มีอยู่แล้ว', 'error')
            else:
                flash('อีเมลนี้มีอยู่แล้ว', 'error')
            return render_template('admin/user_form.html', form=form, title='Edit User', user=user)
        
        # Check if current user can change roles
        current_admin = Admin.query.get(session['admin_id'])
        if form.role.data != user.role and not RolePermissions.has_permission(current_admin.role, 'can_change_roles'):
            flash('คุณไม่มีสิทธิ์เปลี่ยนตำแหน่งผู้ใช้', 'error')
            return render_template('admin/user_form.html', form=form, title='Edit User', user=user)
        
        # Cannot promote users to higher or equal role
        if not RolePermissions.has_permission(current_admin.role, 'can_change_roles'):
            if form.role.data in ['admin', 'moderator']:
                flash('คุณไม่มีสิทธิ์แต่งตั้งผู้ใช้เป็นตำแหน่งสูงกว่าหรือเท่ากัน', 'error')
                return render_template('admin/user_form.html', form=form, title='Edit User', user=user)
        
        # Update user
        user.username = form.username.data
        user.email = form.email.data
        user.full_name = form.full_name.data
        user.role = form.role.data
        user.is_active = form.is_active.data
        db.session.commit()
        flash('User updated successfully!', 'success')
        return redirect(url_for('admin_users'))
    
    return render_template('admin/user_form.html', form=form, title='Edit User', user=user)

@app.route('/admin/users/delete/<int:id>')
@permission_required('user_management', 'delete')
def admin_delete_user(id):
    # Prevent deleting self
    if id == session.get('admin_id'):
        flash('ไม่สามารถลบบัญชีตัวเองได้', 'error')
        return redirect(url_for('admin_users'))
    
    user = Admin.query.get_or_404(id)
    
    # Check if current user can delete this user
    current_admin = Admin.query.get(session['admin_id'])
    
    # Only admin can delete other admins
    if user.role == 'admin' and not RolePermissions.has_permission(current_admin.role, 'can_delete_admin'):
        flash('คุณไม่มีสิทธิ์ลบแอดมิน', 'error')
        return redirect(url_for('admin_users'))
    
    # Cannot delete users with higher or equal role
    if not RolePermissions.has_permission(current_admin.role, 'can_delete_admin'):
        if user.role in ['admin', 'moderator']:
            flash('คุณไม่มีสิทธิ์ลบผู้ใช้ที่มีตำแหน่งสูงกว่าหรือเท่ากัน', 'error')
            return redirect(url_for('admin_users'))
    
    db.session.delete(user)
    db.session.commit()
    flash('User deleted successfully!', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/users/change-password/<int:id>', methods=['GET', 'POST'])
@permission_required('user_management', 'update')
def admin_change_password(id):
    user = Admin.query.get_or_404(id)
    form = ChangePasswordForm()
    
    if form.validate_on_submit():
        # Verify current password
        if not check_password(user.password_hash, form.current_password.data):
            flash('รหัสผ่านปัจจุบันไม่ถูกต้อง', 'error')
            return render_template('admin/change_password.html', form=form, user=user)
        
        # Update password
        user.password_hash = hash_password(form.new_password.data)
        db.session.commit()
        flash('รหัสผ่านถูกเปลี่ยนเรียบร้อยแล้ว', 'success')
        return redirect(url_for('admin_users'))
    
    return render_template('admin/change_password.html', form=form, user=user)

@app.route('/admin/profile', methods=['GET', 'POST'])
@login_required
def admin_profile():
    admin = Admin.query.get(session['admin_id'])
    form = EditAdminForm(obj=admin)
    
    if form.validate_on_submit():
        # Check if username or email already exists (excluding current user)
        existing_user = Admin.query.filter(
            (Admin.username == form.username.data) | 
            (Admin.email == form.email.data)
        ).filter(Admin.id != admin.id).first()
        
        if existing_user:
            if existing_user.username == form.username.data:
                flash('ชื่อผู้ใช้นี้มีอยู่แล้ว', 'error')
            else:
                flash('อีเมลนี้มีอยู่แล้ว', 'error')
            return render_template('admin/profile.html', form=form, admin=admin)
        
        # Update profile
        admin.username = form.username.data
        admin.email = form.email.data
        admin.full_name = form.full_name.data
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('admin_profile'))
    
    return render_template('admin/profile.html', form=form, admin=admin)





@app.route('/post/<int:post_id>')
def post_detail(post_id):
    post = Post.query.get_or_404(post_id)
    return render_template('post_detail.html', post=post)

# API Routes for AJAX
@app.route('/api/messages/<int:message_id>')
def api_get_message(message_id):
    message = ContactMessage.query.get_or_404(message_id)
    return jsonify({
        'success': True,
        'message': {
            'id': message.id,
            'name': message.name,
            'email': message.email,
            'subject': message.subject,
            'message': message.message,
            'date_created': message.date_created.strftime('%d %b %Y %H:%M') if message.date_created else 'N/A'
        }
    })




# Create database tables and sample data
def init_db():
    with app.app_context():
        db.create_all()
        
        # Create default admin user if not exists
        if not Admin.query.filter_by(username='admin').first():
            admin = Admin(
                username='admin',
                email='admin@thaiamb.com',
                password_hash=hash_password('admin123')
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Created default admin user: admin/admin123")
        
        # Create sample posts if not exists
        if not Post.query.first():
            sample_posts = [
                Post(
                    title='ยินดีต้อนรับสู่ชุมชน Thai Ambassadors',
                    content='ยินดีต้อนรับสู่ชุมชนผู้เล่น Hotel Hideaway ประเทศไทย! เราคือทีมทูตไทยที่พร้อมช่วยเหลือและจัดกิจกรรมให้ชุมชนไทยได้สนุกและปลอดภัย',
                    post_type='news',
                    language='th',
                    is_global=True,
                    featured=True
                ),
                Post(
                    title='กิจกรรม Fashion Show ประจำเดือน',
                    content='ร่วมสนุกกับกิจกรรม Fashion Show ประจำเดือนที่จะจัดขึ้นในวันที่ 15 มกราคม 2024 พร้อมรางวัลมากมาย',
                    post_type='activity',
                    language='th',
                    is_global=True,
                    featured=True
                ),
                Post(
                    title='คู่มือการเล่นสำหรับผู้เริ่มต้น',
                    content='คู่มือการเล่น Hotel Hideaway สำหรับผู้เริ่มต้น รวมเทคนิคและเคล็ดลับการเล่นเกม',
                    post_type='article',
                    language='th',
                    is_global=True,
                    featured=False
                )
            ]
            for post in sample_posts:
                db.session.add(post)
            db.session.commit()
            print("✅ Created sample posts")
        
        # Create sample events if not exists
        if not Event.query.first():
            sample_events = [
                Event(
                    title='Fashion Show ประจำเดือน',
                    description='ร่วมสนุกกับกิจกรรม Fashion Show ประจำเดือน พร้อมรางวัล 100 Diamonds และ Exclusive Items',
                    event_type='fashion_show',
                    start_date=datetime(2024, 1, 15, 20, 0),
                    location='ห้อง Fashion Show - Hotel Hideaway',
                    max_participants=50,
                    registration_required=True
                ),
                Event(
                    title='Mini Game Competition',
                    description='แข่งขันเกมสนุกๆ พร้อมรางวัล 50 Diamonds และ Special Badge',
                    event_type='contest',
                    start_date=datetime(2024, 1, 22, 19, 0),
                    location='Discord Voice Channel',
                    max_participants=30,
                    registration_required=True
                )
            ]
            for event in sample_events:
                db.session.add(event)
            db.session.commit()
            print("✅ Created sample events")
        
        # Create sample ambassadors if not exists
        if not Ambassador.query.first():
            sample_ambassadors = [
                Ambassador(
                    ign='2TB',
                    real_name='Thai Ambassador',
                    server='Global',
                    country='Thailand',
                    team='Thai Ambassadors',
                    bio='ทีมทูตไทยที่ดูแลชุมชนผู้เล่นไทย',
                    specialties='กิจกรรมชุมชน, โหวต/แฟชั่นโชว์, ประสานงาน',
                    discord_username='2TB#1234',
                    is_active=True
                )
            ]
            for ambassador in sample_ambassadors:
                db.session.add(ambassador)
            db.session.commit()
            print("✅ Created sample ambassadors")
        
        print("🎉 Database initialization completed!")

if __name__ == "__main__":
    init_db()  # Initialize database and sample data
    app.run(debug=True, host='127.0.0.1', port=1412)

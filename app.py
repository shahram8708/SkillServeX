from flask import Flask, render_template, redirect, url_for, request, flash, session, send_from_directory, abort, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_bcrypt import Bcrypt
import random
from datetime import datetime
import secrets 
import string 
import re
import os
import bcrypt
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash
from flask_mail import Mail, Message
from flask_session import Session
from datetime import timedelta
import google.generativeai as genai
import json
from flask_socketio import SocketIO
from flask_socketio import join_room

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://skillservex_i4mv_user:5zDKg7Ib1qM1bGJCwYnjqbHx5WJBHIym@dpg-cvrk2sali9vc739h3mbg-a.singapore-postgres.render.com/skillservex_i4mv'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

app.config['SESSION_TYPE'] = 'sqlalchemy'
app.config['SESSION_SQLALCHEMY'] = db
app.config['SESSION_PERMANENT'] = True 
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=365) 
socketio = SocketIO(app)
Session(app)
app.config['SECRET_KEY'] = secrets.token_hex(16) 
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USERNAME'] = 'multimosaic.help@gmail.com'  
app.config['MAIL_PASSWORD'] = 'fzrj elkl cvkw aggr'
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_DEFAULT_SENDER'] = 'multimosaic.help@gmail.com'  
from flask_migrate import Migrate
migrate = Migrate(app, db)

mail = Mail(app)

@app.route('/our_team')
def our_team():
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = []  
        
    return render_template('our_team.html', unread_count=unread_count, notifications=notifications)

@app.route('/contact', methods=['GET'])
def contact():
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 

    return render_template('contact.html', unread_count=unread_count, notifications=notifications)

@app.route('/terms_conditions')
def terms_conditions():
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = []  

    return render_template('terms_conditions.html', unread_count=unread_count, notifications=notifications)

@app.route('/privacy_policy')
def privacy_policy():
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:                   
        unread_count = 0
        notifications = []  
    
    return render_template('privacy_policy.html', unread_count=unread_count, notifications=notifications)

@app.route('/chatbot')
@login_required
def chatbot():
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return render_template('chatbot.html', unread_count=unread_count, notifications=notifications)

@app.route('/send_message', methods=['POST'])
def send_message():
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    message = request.form['message']

    msg = Message(
        subject='SkillServeX Contact Form Submission',
        sender='multimosaic.help@gmail.com',
        recipients=['multimosaic.help@gmail.com']
    )
    msg.body = f"Name: {name}\nEmail: {email}\nPhone: {phone}\nMessage: {message}"

    try:
        mail.send(msg)
        flash('Your message has been sent!', 'success')
    except Exception as e:
        flash(f'An error occurred: {str(e)}', 'danger')
    
    return redirect(url_for('contact'))

user_followers = db.Table('user_followers',
    db.Column('follower_id', db.Integer, db.ForeignKey('user.id')),
    db.Column('followed_id', db.Integer, db.ForeignKey('user.id'))
)

class Subscription(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    transaction_number = db.Column(db.String(100), nullable=False)
    subscription_type = db.Column(db.String(50), nullable=False)
    subscription_date = db.Column(db.DateTime, default=datetime.utcnow)
    expiry_date = db.Column(db.DateTime, nullable=False)

    user = db.relationship('User', backref='subscriptions', lazy=True)

class ProfileView(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    viewer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    viewed_at = db.Column(db.DateTime, default=datetime.utcnow)
    email_sent = db.Column(db.Boolean, default=False)
    
    user = db.relationship('User', foreign_keys=[user_id])
    viewer = db.relationship('User', foreign_keys=[viewer_id])

@app.route('/user_profile/<int:user_id>')
@login_required
def user_profile(user_id):
    user = User.query.get_or_404(user_id)
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    groups = Group.query.filter_by(created_by=user.id).all()
    users = User.query.all()

    service_expert_details = None
    request_status = None
    show_button = False

    if user.user_type == 'service_experts':
        
        request = ServiceExpertRequest.query.filter_by(user_id=current_user.id, service_expert_id=user.id).first()

        if request:
            
            if request.status == 'confirmed':
                request_status = "Confirmed"
                show_button = False
            elif request.status == 'rejected':
                request_status = "Rejected"
                show_button = False
            else:
                request_status = "Pending"
                show_button = False
        else:
            
            request_status = "No Request"
            show_button = True

        service_expert_details = {
            "id": user.id,
            "username": user.username,
            "skills": json.loads(user.skills) if user.skills else [],
            "availability": user.availability_schedule,
            "status": request_status,
        }

    if current_user.subscription_status != 'Active':
        total_views = ProfileView.query.filter_by(viewer_id=current_user.id).count()

        if total_views >= 1000000:
            flash("You need to upgrade your subscription to view more profiles.", "danger")
            return redirect(url_for('home'))

    if current_user.id != user_id:
        existing_view = ProfileView.query.filter(
            ProfileView.user_id == user_id,
            ProfileView.viewer_id == current_user.id,
            db.func.date(ProfileView.viewed_at) == datetime.utcnow().date()
        ).first()

        if not existing_view or not existing_view.email_sent:
            send_profile_view_notification(
                to_email=user.email,
                viewer_username=current_user.username,
                viewer_user_id=current_user.id
            )

            profile_view = ProfileView(
                user_id=user_id,
                viewer_id=current_user.id,
                email_sent=True
            )
            db.session.add(profile_view)

            notification = Notification(
                user_id=user_id,
                sender_id=current_user.id,
                notification_type="profile_view",
                is_read=False
            )
            db.session.add(notification)
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                flash(f'An error occurred: {str(e)}', 'danger')
        else:
            existing_view.viewed_at = datetime.utcnow()
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                flash(f'An error occurred: {str(e)}', 'danger')

    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    ratings = Rating.query.filter_by(rated_user_id=user_id).all()
    if ratings:
        avg_rating = sum(rating.rating for rating in ratings) / len(ratings)
    else:
        avg_rating = 0
    return render_template(
        'user_profile.html',
        user=user,
        unread_count=unread_count,
        notifications=notifications,
        groups=groups,
        users=users,
        service_expert_details=service_expert_details,
        show_button=show_button, avg_rating=avg_rating
    )

def send_profile_view_notification(to_email, viewer_username, viewer_user_id):
    viewer_profile_link = url_for('user_profile', user_id=viewer_user_id, _external=True)
    chat_link = url_for('chat', user_id=viewer_user_id, _external=True) 

    msg = Message(
        subject="Someone viewed your profile on SkillServeX!",
        recipients=[to_email],
        body=(f"Hello,\n\n"
              f"{viewer_username} just visited your profile on SkillServeX! 🎉\n\n"
              f"Check out their profile here: {viewer_profile_link}\n"
              f"Start a chat here: {chat_link}\n\n"
              "Don't miss out on connecting with them!\n\n"
              "Thank you for being a part of SkillServeX.\n\n"
              "Best Regards,\n"
              "The SkillServeX Team 🤝")
    )
    mail.send(msg)

@app.route('/profile/<int:user_id>')
@login_required
def profile(user_id):
    if current_user.is_authenticated:
        user = current_user  
        groups = Group.query.filter_by(created_by=user.id).all()
        groupss = Group.query.join(GroupMembership).filter(
            GroupMembership.user_id == current_user.id 
        ).filter(
            GroupMembership.is_admin == False  
        ).all()
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
        users = User.query.all() 
        ratings = Rating.query.filter_by(rated_user_id=user_id).all()
        if ratings:
            avg_rating = sum(rating.rating for rating in ratings) / len(ratings)
        else:
            avg_rating = 0
        service_requests = ServiceExpertRequest.query.filter_by(service_expert_id=user.id, status='arrived').all()
        total_earnings = sum(req.service_expert.hourly_charge for req in service_requests if req.service_expert and req.service_expert.hourly_charge)
        user.total_earnings = total_earnings
        return render_template('profile.html', user=user, unread_count=unread_count, notifications=notifications, groups=groups, users=users, groupss=groupss, avg_rating=avg_rating, total_earnings=total_earnings)
    else:
        flash('Please log in to access your profile.')
        return redirect(url_for('login'))

@app.route('/process_payment', methods=['POST'])
@login_required
def process_payment():
    subscription_type = request.form['subscription_type']
    transaction_number = request.form['transaction_number']

    expiry_date = calculate_expiry(subscription_type)

    subscription = Subscription(
        user_id=current_user.id,
        transaction_number=transaction_number,
        subscription_type=subscription_type,
        subscription_date=datetime.utcnow(),
        expiry_date=expiry_date
    )
    db.session.add(subscription)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    admin_email = 'multimosaic.help@gmail.com' 
    msg = Message('New Subscription Alert',
                  recipients=[admin_email])
    msg.body = f"""
A new subscription has been created:

User Details:
- User ID: {current_user.id}
- Name: {current_user.username}
- Email: {current_user.email}

Subscription Details:
- Subscription Type: {subscription_type}
- Transaction Number: {transaction_number}
- Expiry Date: {expiry_date if expiry_date else 'Lifetime'}

Best regards,
The SkillServeX Team 🤝
    """
    mail.send(msg)

    current_user.subscription_status = "Pending Confirmation"
    current_user.subscription_type = subscription_type
    current_user.subscription_expiry = expiry_date if expiry_date else None
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    return redirect(url_for('subscription_status'))

from datetime import datetime, timedelta

def calculate_expiry(subscription_type):
    if subscription_type == '1 Month':
        return datetime.utcnow() + timedelta(days=30)
    elif subscription_type == '3 Months':
        return datetime.utcnow() + timedelta(days=90)
    elif subscription_type == '6 Months':
        return datetime.utcnow() + timedelta(days=180)
    elif subscription_type == '1 Year':
        return datetime.utcnow() + timedelta(days=365)
    elif subscription_type == 'Lifetime':
        return datetime.utcnow() + timedelta(days=365 * 100)
    return None 

@app.route('/subscribe', methods=['GET', 'POST'])
@login_required
def subscribe():
    if current_user.subscription_status in ['Active', 'Pending Confirmation', 'Expired']:
        return redirect(url_for('subscription_status'))
    
    if request.method == 'POST':
        subscription_type = request.form.get('subscription_type')
        transaction_number = request.form.get('transaction_number')

        if subscription_type == '1 Month':
            expiry_date = datetime.utcnow() + timedelta(days=30)
        elif subscription_type == '3 Months':
            expiry_date = datetime.utcnow() + timedelta(days=90)
        elif subscription_type == '6 Months':
            expiry_date = datetime.utcnow() + timedelta(days=180)
        elif subscription_type == '1 Year':
            expiry_date = datetime.utcnow() + timedelta(days=365)
        elif subscription_type == 'Lifetime':
            expiry_date = None 

        subscription = Subscription(
            user_id=current_user.id,
            transaction_number=transaction_number,
            subscription_type=subscription_type,
            expiry_date=expiry_date
        )
        db.session.add(subscription)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        current_user.subscription_status = "Pending Confirmation"
        current_user.subscription_type = subscription_type
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        return redirect(url_for('subscription_status'))  
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return render_template('subscription.html', unread_count=unread_count, notifications=notifications) 

@app.route('/admin/subscriptions')
def admin_subscriptions():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    subscriptions = Subscription.query.join(User).filter(User.subscription_status.in_(['Pending Confirmation', 'Active'])).all()

    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()

    return render_template('admin_dashboard.html', 
                           subscriptions=subscriptions, 
                           unread_count=unread_count, 
                           notifications=notifications)

@app.route('/admin/approve_subscription/<int:subscription_id>', methods=['POST'])
def approve_subscription(subscription_id):
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    
    subscription = Subscription.query.get(subscription_id)
    user = subscription.user

    subscription.status = 'Approved'
    user.subscription_status = 'Active'
    user.subscription_expiry = subscription.expiry_date
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    msg = Message('Your Subscription is Approved',
                  recipients=[user.email])
    msg.body = f"""
Congratulations, your subscription has been approved!

Subscription Details:
- Subscription Type: {subscription.subscription_type}
- Transaction Number: {subscription.transaction_number}
- Expiry Date: {subscription.expiry_date if subscription.expiry_date else 'Lifetime'}

Thank you for subscribing!

Best regards,
The SkillServeX Team 🤝
    """
    mail.send(msg)

    return redirect(url_for('admin_dashboard'))

@app.route('/subscription/status')
@login_required
def subscription_status():
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return render_template('subscription_status.html', user=current_user, unread_count=unread_count, notifications=notifications)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    active_session = db.Column(db.String(150), nullable=True)
    is_verified = db.Column(db.Boolean, default=False)
    hourly_charge = db.Column(db.Float)
    points = db.Column(db.Integer, default=0)
    address = db.Column(db.String(255), nullable=True)
    address_service_experts = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(15), nullable=True)
    phone_service_experts = db.Column(db.String(15), nullable=True)
    skills = db.Column(db.JSON, nullable=True)
    work_experience = db.Column(db.Integer, nullable=True)
    subscription_status = db.Column(db.String(50), nullable=True)
    subscription_type = db.Column(db.String(50), nullable=True)
    subscription_expiry = db.Column(db.DateTime, nullable=True)
    certificates = db.Column(db.Text, nullable=True)  
    availability_schedule = db.Column(db.Text, nullable=True)  
    portfolio = db.Column(db.Text, nullable=True)  
    profile_verification = db.Column(db.Text, nullable=True, default="Pending Verification")
    user_type = db.Column(db.String(50), nullable=False, default='normal_user') 
    total_earnings = db.Column(db.Float, default=0.0)
 
    def get_enrollment_number(self):
        return self.email 
    
    followed = db.relationship(
        'User', secondary=user_followers,
        primaryjoin=(user_followers.c.follower_id == id),
        secondaryjoin=(user_followers.c.followed_id == id),
        backref=db.backref('followers', lazy='dynamic'), lazy='dynamic')

    def follow(self, user):
        if not self.is_following(user):
            self.followed.append(user)

    def unfollow(self, user):
        if self.is_following(user):
            self.followed.remove(user)

    def is_following(self, user):
        return self.followed.filter(user_followers.c.followed_id == user.id).count() > 0
    
    def follower_count(self):
        return self.followers.count()

    def followed_count(self):
        return self.followed.count()

class Group(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(150), nullable=True)
    is_public = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    members = db.relationship('GroupMembership', backref='group', lazy=True)
    group_messages = db.relationship('GroupMessage', backref='group', lazy=True)

class GroupMembership(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    is_approved = db.Column(db.Boolean, default=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_admin = db.Column(db.Boolean, default=False)

class GroupMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

@app.route('/promote_to_admin/<int:group_id>/<int:user_id>', methods=['POST'])
@login_required
def promote_to_admin(group_id, user_id):
    group = Group.query.get_or_404(group_id)

    if group.created_by != current_user.id:
        flash("Only the group admin can promote members.", "danger")
        return redirect(url_for('group_list'))

    membership = GroupMembership.query.filter_by(group_id=group_id, user_id=user_id).first()
    
    if membership and not membership.is_admin:
        membership.is_admin = True
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        admin_notification = Notification(
            user_id=membership.user.id,
            sender_id=current_user.id,
            notification_type='admin_promotion',
            msg=f'You have been promoted to admin in the group {group.name}.',
            is_read=False
        )
        db.session.add(admin_notification)

        group_list_url = url_for('group_list', _external=True)
        msg = Message(
            subject="Admin Promotion Notification",
            recipients=[membership.user.email],
            body=f"Dear {membership.user.username},\n\n"
                 f"You have been promoted to admin in the group '{group.name}'.\n\n"
                 f"Click here to view your groups: {group_list_url}\n\n"
                 "Best regards,\nThe SkillServeX Team 🤝"
        )
        mail.send(msg)

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        flash(f'{membership.user.username} has been promoted to admin.', 'success')
    else:
        flash('User is already an admin or not found in the group.', 'danger')
    
    return redirect(url_for('group_chat', group_id=group.id))

@app.route('/demote_from_admin/<int:group_id>/<int:user_id>', methods=['POST'])
@login_required
def demote_from_admin(group_id, user_id):
    group = Group.query.get_or_404(group_id)

    if group.created_by != current_user.id:
        flash("Only the group admin can demote members.", "danger")
        return redirect(url_for('group_list'))

    membership = GroupMembership.query.filter_by(group_id=group_id, user_id=user_id).first()
    
    if membership and membership.is_admin:
        membership.is_admin = False
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        admin_notification = Notification(
            user_id=membership.user.id,
            sender_id=current_user.id,
            notification_type='admin_demotion',
            msg=f'You have been demoted from admin in the group {group.name}.',
            is_read=False
        )
        db.session.add(admin_notification)

        group_list_url = url_for('group_list', _external=True)
        msg = Message(
            subject="Admin Demotion Notification",
            recipients=[membership.user.email],
            body=f"Dear {membership.user.username},\n\n"
                 f"You have been demoted from admin in the group '{group.name}'.\n\n"
                 f"Click here to view your groups: {group_list_url}\n\n"
                 "Best regards,\nThe SkillServeX Team 🤝"
        )
        mail.send(msg)

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        flash(f'{membership.user.username} has been demoted from admin.', 'success')
    else:
        flash('User is not an admin or not found in the group.', 'danger')
    
    return redirect(url_for('group_chat', group_id=group.id))

@app.route('/create_group', methods=['GET', 'POST'])
@login_required
def create_group():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        is_public = request.form.get('is_public') == 'public'
        
        new_group = Group(name=name, description=description, is_public=is_public, created_by=current_user.id)
        db.session.add(new_group)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        flash('Group created successfully', 'success')
        return redirect(url_for('group_list'))
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return render_template('create_group.html', unread_count=unread_count, notifications=notifications)

@app.route('/groups')
@login_required
def group_list():
    groups = Group.query.all()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    users = User.query.all() 
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return render_template('group_list.html', groups=groups, users=users, unread_count=unread_count, notifications=notifications)

class DeletedMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message_id = db.Column(db.Integer, db.ForeignKey('group_message.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

@app.route('/delete_chats/<int:group_id>', methods=['POST'])
@login_required
def delete_chats(group_id):

    group = Group.query.get_or_404(group_id)

    membership = GroupMembership.query.filter_by(group_id=group.id, user_id=current_user.id).first()

    if not membership or not membership.is_admin:

        if group.created_by != current_user.id:
            flash("Only the group admin can delete messages.", "danger")
            return redirect(url_for('group_list'))

    messages = GroupMessage.query.filter_by(group_id=group_id).all()

    if not messages:
        flash("No chat messages found for this group.", "info")
        return redirect(url_for('group_list'))

    deleted_count = 0

    for message in messages:

        db.session.delete(message)

        deleted_message = DeletedMessage(user_id=current_user.id, message_id=message.id)
        db.session.add(deleted_message)
        
        deleted_count += 1

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    if deleted_count > 0:
        flash(f"{deleted_count} chat message(s) have been deleted on this device.", "success")
    else:
        flash("No chat messages to delete.", "info")

    return redirect(url_for('group_list'))

@app.route('/delete_group/<int:group_id>', methods=['POST'])
@login_required
def delete_group(group_id):
    group = Group.query.get_or_404(group_id)

    if group.created_by != current_user.id:
        flash("Only the group admin can delete the group.", "danger")
        return redirect(url_for('group_list'))

    GroupMembership.query.filter_by(group_id=group_id).delete()

    GroupMessage.query.filter_by(group_id=group_id).delete()

    db.session.delete(group)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')
    
    flash("Group and all its messages and members have been deleted.", "success")
    return redirect(url_for('group_list'))

@app.route('/edit_group/<int:group_id>', methods=['GET', 'POST'])
@login_required
def edit_group(group_id):
    group = Group.query.get_or_404(group_id)
    if group.created_by != current_user.id:
        flash("Only the group admin can edit this group.", "danger")
        return redirect(url_for('group_list'))
    
    if request.method == 'POST':
        group.name = request.form.get('name')
        group.description = request.form.get('description')
        group.is_public = request.form.get('is_public') == 'on'
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        flash("Group details updated successfully.", "success")
        return redirect(url_for('group_list'))
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return render_template('edit_group.html', group=group, unread_count=unread_count, notifications=notifications)

@app.route('/join_group/<int:group_id>', methods=['POST'])
@login_required
def join_group(group_id):
    group = Group.query.get_or_404(group_id)

    existing_membership = GroupMembership.query.filter_by(user_id=current_user.id, group_id=group.id).first()
    
    if not existing_membership:

        membership = GroupMembership(user_id=current_user.id, group_id=group.id, is_approved=group.is_public)
        db.session.add(membership)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        group_list_url = url_for('group_list', _external=True)

        if group.is_public:

            admin_notification = Notification(
                user_id=group.created_by,
                sender_id=current_user.id,
                notification_type='join_request',
                msg=f'User {current_user.username} has joined your public group {group.name}.',
                is_read=False
            )
            db.session.add(admin_notification)
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                flash(f'An error occurred: {str(e)}', 'danger')

            admin_email = User.query.get(group.created_by).email
            msg = Message(
                subject="User Joined Your Group",
                recipients=[admin_email],
                body=f"Dear Group Admin,\n\n"
                     f"User {current_user.username} has joined your public group '{group.name}'.\n\n"
                     f"View all your groups here: {group_list_url}\n\n"
                     "Best regards,\nThe SkillServeX Team 🤝"
            )
            mail.send(msg)

            flash('Joined group successfully. The admin has been notified.', 'success')
        else:

            admin_notification = Notification(
                user_id=group.created_by,
                sender_id=current_user.id,
                notification_type='join_request',
                msg=f'User {current_user.username} has requested to join your private group {group.name}.',
                is_read=False
            )
            db.session.add(admin_notification)
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                flash(f'An error occurred: {str(e)}', 'danger')

            admin_email = User.query.get(group.created_by).email
            msg = Message(
                subject="Join Request Notification",
                recipients=[admin_email],
                body=f"Dear Group Admin,\n\n"
                     f"User {current_user.username} has requested to join your private group '{group.name}'.\n\n"
                     f"View all your groups here: {group_list_url}\n\n"
                     "Best regards,\nThe SkillServeX Team 🤝"
            )
            mail.send(msg)

            flash('Join request sent', 'info')
    else:
        flash('Already requested to join or are a member of this group.', 'warning')

    return redirect(url_for('group_list'))

@app.route('/leave_group/<int:group_id>', methods=['POST'])
@login_required
def leave_group(group_id):
    group = Group.query.get_or_404(group_id)
    membership = GroupMembership.query.filter_by(user_id=current_user.id, group_id=group.id, is_approved=True).first()
    
    if membership:
        db.session.delete(membership)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        flash('Left group successfully', 'info')
    else:
        flash('Not a member of the group.', 'warning')
    
    return redirect(url_for('group_list'))

@app.route('/approve_member/<int:membership_id>', methods=['POST'])
@login_required
def approve_member(membership_id):
    membership = GroupMembership.query.get_or_404(membership_id)
    group = Group.query.get(membership.group_id)

    if group.created_by != current_user.id:
        flash('Only the group admin can approve members', 'danger')
    else:
        membership.is_approved = True
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        user_notification = Notification(
            user_id=membership.user_id,
            sender_id=current_user.id,
            notification_type='approval',
            msg=f'Your request to join the group {group.name} has been approved.',
            is_read=False
        )
        db.session.add(user_notification)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        user = User.query.get(membership.user_id)

        if user:
            group_list_url = url_for('group_list', _external=True)

            msg = Message(
                subject=f"Your request to join {group.name} has been approved",
                recipients=[user.email],
                body=f"Dear {user.username},\n\n"
                     f"Your request to join the group '{group.name}' has been approved by the group admin.\n\n"
                     f"You can view your groups here: {group_list_url}\n\n"
                    "Best regards,\nThe SkillServeX Team 🤝"
        )
        mail.send(msg)

        flash('Member approved successfully', 'success')
    
    return redirect(url_for('group_chat', group_id=group.id))

@app.route('/reject_member/<int:membership_id>', methods=['POST'])
@login_required
def reject_member(membership_id):
    membership = GroupMembership.query.get_or_404(membership_id)
    group = membership.group
    
    if group.created_by != current_user.id:
        flash('Only the group admin can reject members', 'danger')
        return redirect(url_for('group_chat', group_id=group.id))
    else:
        db.session.delete(membership)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        user_notification = Notification(
            user_id=membership.user_id,
            sender_id=current_user.id,
            notification_type='rejection',
            msg=f'Your request to join the group {group.name} has been rejected.',
            is_read=False
        )
        db.session.add(user_notification)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        user = User.query.get(membership.user_id)

        if user:
            group_list_url = url_for('group_list', _external=True)

            msg = Message(
                subject=f"Your request to join {group.name} has been rejected",
                recipients=[user.email],
                body=f"Dear {user.username},\n\n"
                     f"Unfortunately, your request to join the group '{group.name}' has been rejected by the group admin.\n\n"
                     f"You can view all your groups here: {group_list_url}\n\n"
                     "Best regards,\nThe SkillServeX Team 🤝"
        )
        mail.send(msg)

        flash('Member rejected and removed from the pending list', 'danger')

    return redirect(url_for('group_chat', group_id=group.id))

from sqlalchemy.orm import joinedload

@app.route('/remove_member/<int:group_id>/<int:user_id>', methods=['POST'])
@login_required
def remove_member(group_id, user_id):
    group = Group.query.get_or_404(group_id)

    if group.created_by != current_user.id:
        flash('You are not authorized to remove members from this group.', 'danger')
        return redirect(url_for('group_list'))

    membership = GroupMembership.query.options(joinedload(GroupMembership.user)).filter_by(group_id=group_id, user_id=user_id).first()
    
    if membership:
        db.session.delete(membership)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        flash(f'User {membership.user.username} has been removed from the group.', 'success')
    else:
        flash('User not found in this group.', 'danger')
    
    return redirect(url_for('group_chat', group_id=group_id))

@app.route('/group/<int:group_id>')
@login_required
def group_chat(group_id):
    group = Group.query.get_or_404(group_id)

    if group.created_by == current_user.id:

        group_messages = GroupMessage.query.filter_by(group_id=group.id).order_by(GroupMessage.timestamp).all()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        return render_template('group_chat.html', group=group, group_messages=group_messages, unread_count=unread_count, notifications=notifications)

    membership = GroupMembership.query.filter_by(user_id=current_user.id, group_id=group.id).first()
    if not membership:
        flash('You are not a member of this group.', 'danger')
        return redirect(url_for('group_list'))
    
    if not membership.is_approved:
        flash('Access Denied. Please wait for approval.', 'danger')
        return redirect(url_for('group_list'))

    group_messages = GroupMessage.query.filter_by(group_id=group.id).order_by(GroupMessage.timestamp).all()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()

    return render_template('group_chat.html', group=group, group_messages=group_messages, unread_count=unread_count, notifications=notifications)

@app.route('/send/<int:group_id>', methods=['POST'])
@login_required
def send(group_id):

    content = request.form.get('content')
    
    if not content:
        flash("Message cannot be empty!", "warning")
        return redirect(url_for('group_chat', group_id=group_id))

    new_group_message = GroupMessage(user_id=current_user.id, group_id=group_id, content=content)
    db.session.add(new_group_message)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    group_members = GroupMembership.query.filter_by(group_id=group_id).all()

    group = Group.query.get_or_404(group_id)
    admin_id = group.created_by

    for membership in group_members:
        if membership.user_id != current_user.id:

            notification_msg = f"New message in group '{new_group_message.group.name}' from {current_user.username}: {new_group_message.content}"

            notification = Notification(
                user_id=membership.user_id,
                sender_id=current_user.id,
                notification_type="group_message",
                msg=notification_msg,
                is_read=False
            )
            db.session.add(notification)

    if admin_id != current_user.id and admin_id not in [member.user_id for member in group_members]:
        admin_notification = Notification(
            user_id=admin_id,
            sender_id=current_user.id,
            notification_type="group_message",
            msg=f"New message in group '{new_group_message.group.name}' from {current_user.username}: {new_group_message.content}",
            is_read=False
        )
        db.session.add(admin_notification)

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    return redirect(url_for('group_chat', group_id=group_id))

@app.route('/group_chat_updates/<int:group_id>', methods=['GET'])
@login_required
def group_chat_updates(group_id):
    last_message_id = int(request.args.get('last_message_id', 0))
    new_messages = GroupMessage.query.filter(GroupMessage.group_id == group_id, GroupMessage.id > last_message_id).order_by(GroupMessage.timestamp).all()
    return jsonify([
        {
            'id': message.id,
            'user_id': message.user.id,
            'username': message.user.username,
            'content': message.content,
            'timestamp': message.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        }
        for message in new_messages
    ])

@app.template_filter('fromjson')
def fromjson_filter(value):
    return json.loads(value)

genai.configure(api_key="api_key")

def analyze_service_experts_details(details):
    model = genai.GenerativeModel('gemini-1.5-flash')

    analysis_prompt = f"""
    Verify the authenticity of the following service_experts profile details. Check if the skills, experience, and other provided data seem realistic. Provide an assessment of whether this is a real or fake profile.
    
    Service Expert Details:
    {json.dumps(details, indent=2)}
    
    Response should only be:
    - Real or Fake
    """

    response = model.generate_content(analysis_prompt)
    return response.text 

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        
        username = request.form.get('username')
        user_type = request.form.get('user_type')  
        
        existing_user = User.query.filter_by(username=username).first()
        if existing_user and existing_user.id != current_user.id:
            flash('This username is already taken. Please choose a different one.', 'danger')
            return redirect(request.url)

        current_user.username = username
        if user_type:  
            current_user.user_type = user_type  

        if user_type == 'normal_user':
            current_user.address = request.form.get('address')
            current_user.phone = request.form.get('phone')
        elif user_type == 'service_experts':
            current_user.address_service_experts = request.form.get('address_service_experts')
            current_user.phone_service_experts = request.form.get('phone_service_experts')
          
            skills_list = request.form.getlist('skills[]')  
            current_user.skills = json.dumps(skills_list)

            hourly_charge = request.form.get('hourly_charge')
            if hourly_charge:
                current_user.hourly_charge = float(hourly_charge)

            current_user.work_experience = int(request.form.get('work_experience', 0))

            
            availability_days = request.form.getlist('availability_day[0][]')
            start_time = request.form.get('availability_start[0]')
            end_time = request.form.get('availability_end[0]')
            if availability_days and start_time and end_time:
                schedule = {
                    "days": availability_days,
                    "start_time": start_time,
                    "end_time": end_time
                }
                current_user.availability_schedule = json.dumps(schedule)

            
            portfolio_titles = request.form.getlist('portfolio_title[]')
            portfolio_descriptions = request.form.getlist('portfolio_description[]')
            portfolio_images = request.files.getlist('portfolio_image[]')

            
            from uuid import uuid4

            existing_portfolios = json.loads(current_user.portfolio) if current_user.portfolio else []

            
            for portfolio in existing_portfolios:
                if 'id' not in portfolio:
                    portfolio['id'] = str(uuid4())

            remove_portfolio_ids = request.form.getlist('remove_portfolios[]')
            updated_portfolios = [
                portfolio for portfolio in existing_portfolios
                if portfolio['id'] not in remove_portfolio_ids
            ]

            
            for title, description, image in zip(portfolio_titles, portfolio_descriptions, portfolio_images):
                if image:
                    filename = secure_filename(image.filename)
                    image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    updated_portfolios.append({
                        "id": str(uuid4()),  
                        "title": title,
                        "description": description,
                        "image": filename
                    })

            current_user.portfolio = json.dumps(updated_portfolios)

            
            certificate_files = request.files.getlist('certificates[]')

            
            existing_certificates = json.loads(current_user.certificates) if current_user.certificates else []
            remove_certificate_ids = request.form.getlist('remove_certificates[]')  

            
            updated_certificates = [
                cert for cert in existing_certificates
                if cert not in remove_certificate_ids
            ]

            
            for certificate in certificate_files:
                if certificate:
                    filename = secure_filename(certificate.filename)
                    certificate.save(os.path.join(app.config['UPLOAD_FOLDER'], 'certificates', filename))
                    updated_certificates.append(filename)

            current_user.certificates = json.dumps(updated_certificates)

            service_experts_details = {
                "username": username,
                "address": request.form.get('address_service_experts'),
                "phone": request.form.get('phone_service_experts'),
                "skills": skills_list,
                "hourly_charge": request.form.get('hourly_charge'),
                "work_experience": request.form.get('work_experience', 0),
                "availability_schedule": schedule
            }

            # verification_response = analyze_service_experts_details(service_experts_details)

            # current_user.profile_verification = verification_response if verification_response else "Verification Failed"

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile', user_id=current_user.id))
    
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()

    
    skills = json.loads(current_user.skills) if current_user.skills else []
    availability_schedule = json.loads(current_user.availability_schedule) if current_user.availability_schedule else None
    portfolio = json.loads(current_user.portfolio) if current_user.portfolio else []
    certificates = json.loads(current_user.certificates) if current_user.certificates else []

    return render_template(
        'edit_profile.html',
        user=current_user,
        unread_count=unread_count,
        notifications=notifications,
        availability_schedule=availability_schedule,
        portfolio=portfolio,
        skills=skills,
        certificates=certificates  
    )

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

from sqlalchemy import func

class UserSectorView(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    sector_name = db.Column(db.String(150), nullable=False)
    user = db.relationship('User', backref='sector_views')

from datetime import datetime, timedelta
import json
import time
from opencage.geocoder import OpenCageGeocode
from geopy.exc import GeocoderTimedOut
from geopy.distance import geodesic


API_KEY = '4fb4212d14ce46648b9cb9bef37ad7c4'  
geocoder = OpenCageGeocode(API_KEY)


def geocode_with_retry(address, max_retries=3, timeout=10):
    retries = 0
    while retries < max_retries:
        try:
            result = geocoder.geocode(address)
            if result:
                location = result[0]
                return location['geometry']['lat'], location['geometry']['lng']
            return None
        except GeocoderTimedOut:
            retries += 1
            time.sleep(2)  
    return None

from twilio.rest import Client

client = Client('api_key', 'api_key')

def send_whatsapp_notification(to_phone, message_body):
    try:
        message = client.messages.create(
            body=message_body,
            from_='whatsapp:+14155238886',  
            to=f'whatsapp:{to_phone}'
        )
        return True, "WhatsApp message sent successfully."
    except Exception as e:
        return False, f"Error sending WhatsApp message: {str(e)}"

@app.route('/request_service_expert/<int:service_expert_id>', methods=['POST'])
@login_required
def request_service_expert(service_expert_id):
    service_expert = User.query.get(service_expert_id)
    user = current_user

    if not service_expert:
        flash("Service Expert not found.", "danger")
        return redirect(url_for('home'))
    
    if user.subscription_status == 'Active': 
        pass
    else:    
        pending_request = ServiceExpertRequest.query.filter_by(user_id=user.id, status='pending').first()

        if pending_request:
            flash("You already have a pending request. Please wait for it to be processed.", "danger")
            return redirect(url_for('home'))

        
        total_requests = ServiceExpertRequest.query.filter_by(user_id=user.id).count()
        if total_requests >= 1000000:
            flash("You need to upgrade your subscription to make more requests.", "danger")
            return redirect(url_for('home'))

    
    token = ''.join(random.choices(string.ascii_letters + string.digits, k=16))
    description = request.form.get('description', '').strip()
    new_request = ServiceExpertRequest(
        user_id=user.id,
        service_expert_id=service_expert.id,
        token=token,
        status='pending',
        description=description 
    )
    db.session.add(new_request)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')
    
    confirm_url = url_for('confirm_request', token=token, _external=True)
    reject_url = url_for('reject_request', token=token, _external=True)

    msg = Message('Service Expert Request',
                  recipients=[service_expert.email],
                  body=f"""
Hello {service_expert.username},

You have a new request for service_expert from {user.username}.

You can either confirm or reject the request:

Confirm: {confirm_url}
Reject: {reject_url}

User's Name: {user.username}
User's location: {user.address}
User's phone number: {user.phone}

Best Regards,
The SkillServeX Team 🤝
                  """)

    try:
        mail.send(msg)
        flash("Request has been sent to the service_expert.", "success")
    except Exception as e:
        flash(f"Error sending email: {str(e)}", "danger")

    
    whatsapp_message_to_service_expert = f"""
Hello {service_expert.username},

You have a new service_expert request from {user.username}.

You can either confirm or reject the request:

Confirm: {confirm_url}
Reject: {reject_url}

User's Name: {user.username}
User's location: {user.address}
User's phone number: {user.phone}

Best Regards,
The SkillServeX Team 🤝
    """

    
    is_sent, response = send_whatsapp_notification(service_expert.phone_service_experts, whatsapp_message_to_service_expert)
    
    if is_sent:
        flash("WhatsApp notification sent to service_expert successfully.", "success")
    else:
        flash(f"Error sending WhatsApp notification to service_expert: {response}", "danger")

    return redirect(url_for('my_requests'))

@app.route('/my_requests')
@login_required
def my_requests():
    user_requests = ServiceExpertRequest.query.filter_by(user_id=current_user.id).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    avg_ratings = {}
    for req in user_requests:
        service_expert_id = req.service_expert_id
        ratings = Rating.query.filter_by(rated_user_id=service_expert_id).all()
        if ratings:
            avg = sum(r.rating for r in ratings) / len(ratings)
        else:
            avg = 0
        avg_ratings[service_expert_id] = round(avg, 1)
    rated_service_experts = set()
    user_ratings = Rating.query.filter_by(user_id=current_user.id).all()
    for r in user_ratings:
        rated_service_experts.add(r.rated_user_id)
    return render_template('my_requests.html', requests=user_requests, unread_count=unread_count, 
            notifications=notifications, avg_ratings=avg_ratings,
    rated_service_experts=rated_service_experts)

from random import randint

@app.route('/service_expert_requests')
@login_required
def service_expert_requests():
    requests_list = ServiceExpertRequest.query.filter_by(service_expert_id=current_user.id).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return render_template('service_expert_requests.html', requests=requests_list, unread_count=unread_count, 
            notifications=notifications)

@app.route('/service_expert_arrived/<int:request_id>', methods=['POST'])
@login_required
def service_expert_arrived(request_id):
    service_expert_request = ServiceExpertRequest.query.filter_by(id=request_id, service_expert_id=current_user.id, status='confirmed').first()
    if not service_expert_request:
        flash("Request not found or not eligible for arrival confirmation.", "danger")
        return redirect(url_for('service_expert_requests'))
    
    entered_pin = request.form.get('pin')
    if str(entered_pin) == str(service_expert_request.user_pin):
        service_expert_request.status = 'arrived'
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        
        user = User.query.get(service_expert_request.user_id)
        service_expert = User.query.get(service_expert_request.service_expert_id)
        service_expert.total_earnings = (service_expert.total_earnings or 0) + service_expert.hourly_charge
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        user_msg = Message(
            'Service Expert Arrival Confirmed',
            recipients=[user.email],
            body=f"""
Hello {user.username},

The service_expert {service_expert.username} has confirmed his arrival at your location.
Please wait while they complete the work.

Best Regards,
The SkillServeX Team
            """
        )
        service_expert_msg = Message(
            'Arrival Confirmed',
            recipients=[service_expert.email],
            body=f"""
Hello {service_expert.username},

You have successfully confirmed your arrival for the request from {user.username}.
Please proceed with the work and mark it as completed when done.

Best Regards,
The SkillServeX Team
            """
        )
        try:
            mail.send(user_msg)
            mail.send(service_expert_msg)
        except Exception as e:
            flash(f"Error sending email: {str(e)}", "danger")
        
        whatsapp_msg_to_user = f"""
Hello {user.username},

The service_expert {service_expert.username} has confirmed his arrival at your location.
Please wait while they complete the work.

Best Regards,
The SkillServeX Team
        """
        whatsapp_msg_to_service_expert = f"""
Hello {service_expert.username},

You have successfully confirmed your arrival for the request from {user.username}.
Please proceed with the work and mark it as completed when done.

Best Regards,
The SkillServeX Team
        """
        send_whatsapp_notification(user.phone, whatsapp_msg_to_user)
        send_whatsapp_notification(service_expert.phone_service_experts, whatsapp_msg_to_service_expert)
        
        flash("Arrival confirmed. Please click 'Work Completed' once done.", "success")
    else:
        flash("Incorrect PIN. Please try again.", "danger")
    
    return redirect(url_for('service_expert_requests'))

@app.route('/complete_request/<int:request_id>', methods=['POST'])
@login_required
def complete_request(request_id):
    service_expert_request = ServiceExpertRequest.query.filter_by(id=request_id, service_expert_id=current_user.id, status='arrived').first()
    if not service_expert_request:
        flash("Request not found or not eligible for completion.", "danger")
        return redirect(url_for('service_expert_requests'))
    
    service_expert_request.status = 'completed'
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    user = User.query.get(service_expert_request.user_id)
    service_expert = User.query.get(service_expert_request.service_expert_id)

    user_msg = Message(
        'Work Completed',
        recipients=[user.email],
        body=f"""
Hello {user.username},

The service_expert {service_expert.username} has marked the work as completed.
You may now provide your feedback and rating.

Best Regards,
The SkillServeX Team
        """
    )
    service_expert_msg = Message(
        'Work Completed',
        recipients=[service_expert.email],
        body=f"""
Hello {service_expert.username},

You have successfully marked the work as completed for the request from {user.username}.
Thank you for using our service.

Best Regards,
The SkillServeX Team
        """
    )
    try:
        mail.send(user_msg)
        mail.send(service_expert_msg)
    except Exception as e:
        flash(f"Error sending email: {str(e)}", "danger")
    
    whatsapp_msg_to_user = f"""
Hello {user.username},

The service_expert {service_expert.username} has marked the work as completed.
Please provide your feedback and rating.

Best Regards,
The SkillServeX Team
    """
    whatsapp_msg_to_service_expert = f"""
Hello {service_expert.username},

You have successfully marked the work as completed for the request from {user.username}.
Thank you for using our service.

Best Regards,
The SkillServeX Team
    """
    send_whatsapp_notification(user.phone, whatsapp_msg_to_user)
    send_whatsapp_notification(service_expert.phone_service_experts, whatsapp_msg_to_service_expert)

    flash("Work marked as complete.", "success")
    return redirect(url_for('service_expert_requests'))

@app.route('/cancel_request/<int:request_id>', methods=['POST'])
@login_required
def cancel_request(request_id):
    service_expert_request = ServiceExpertRequest.query.filter_by(id=request_id).first()
    if not service_expert_request:
        flash("Request not found.", "danger")
        return redirect(url_for('my_requests'))
    
    if service_expert_request.status in ['pending', 'confirmed']:
        service_expert_request.status = 'cancel'
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        user = User.query.get(service_expert_request.user_id)
        service_expert = User.query.get(service_expert_request.service_expert_id)

        user_msg = Message(
            'Service Expert Request Canceled',
            recipients=[user.email],
            body=f"""
Hello {user.username},

Your service_expert request to {service_expert.username} has been canceled.
You may now send a new request if needed.

Best Regards,
The SkillServeX Team
            """
        )
        service_expert_msg = Message(
            'Service Expert Request Canceled',
            recipients=[service_expert.email],
            body=f"""
Hello {service_expert.username},

The service_expert request from {user.username} has been canceled.
You may now await new requests.

Best Regards,
The SkillServeX Team
            """
        )
        try:
            mail.send(user_msg)
            mail.send(service_expert_msg)
        except Exception as e:
            flash(f"Error sending email: {str(e)}", "danger")

        whatsapp_msg_to_user = f"""
Hello {user.username},

Your service_expert request to {service_expert.username} has been canceled.
You may now send a new request if needed.

Best Regards,
The SkillServeX Team
        """
        whatsapp_msg_to_service_expert = f"""
Hello {service_expert.username},

The service_expert request from {user.username} has been canceled.
You may now await new requests.

Best Regards,
The SkillServeX Team
        """
        send_whatsapp_notification(user.phone, whatsapp_msg_to_user)
        send_whatsapp_notification(service_expert.phone_service_experts, whatsapp_msg_to_service_expert)
        
        flash("Request has been canceled.", "success")
    else:
        flash("This request cannot be canceled.", "danger")
    return redirect(url_for('my_requests'))

@app.route('/confirm_request/<token>', methods=['GET'])
def confirm_request(token):
    request = ServiceExpertRequest.query.filter_by(token=token, status='pending').first()

    if not request:
        flash("Invalid or expired token.", "danger")
        return redirect(url_for('home'))

    
    if request.status == 'confirmed':
        flash("This request has already been confirmed.", "danger")
        return redirect(url_for('home'))

    
    request.status = 'confirmed'
    request.confirmed_at = datetime.now()
    request.user_pin = random.randint(1000, 9999)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    
    user = User.query.get(request.user_id)
    service_expert = User.query.get(request.service_expert_id)

    
    points_increase = 5 + randint(0, 5)  
    service_expert.points += points_increase  
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    user_coords = geocode_with_retry(user.address)  
    if user_coords:
        user_map_url = f"https://www.google.com/maps?q={user_coords[0]},{user_coords[1]}"
    else:
        user_map_url = "Location unavailable"

    
    service_expert_coords = geocode_with_retry(service_expert.address_service_experts)  
    if service_expert_coords:
        service_expert_live_location_url = f"https://www.google.com/maps?q={service_expert_coords[0]},{service_expert_coords[1]}"
    else:
        service_expert_live_location_url = "Live location unavailable"

    
    user_msg = Message(
        'Service Expert Request Confirmed',
        recipients=[user.email],
        body=f"""
Hello {user.username}, 

The service_expert {service_expert.username} has confirmed your request. You can now proceed with the task. 

Service Expert's Name: {service_expert.username}
Service Expert's Location: {service_expert.address_service_experts}
Service Expert's phone number: {service_expert.phone_service_experts}
Service Expert's Fixed Visit Charge: {service_expert.hourly_charge}

A fixed visit charge will be collected. Additional charges may apply after checking the actual work at your home.

Live Location: {service_expert_live_location_url}

User's Confirmation PIN: {request.user_pin}

Best Regards,
The SkillServeX Team 🤝
"""
    )

    
    service_expert_msg = Message(
        'You Confirmed a Service Expert Request',
        recipients=[service_expert.email],
        body=f"""
Hello {service_expert.username},

You have confirmed the service_expert request from {user.username}. 

User's Name: {user.username}
User's Address: {user.address}
User's phone number: {user.phone}
User's Location on Map: {user_map_url}

You have earned {points_increase} points for confirming this request.

Best Regards,
The SkillServeX Team 🤝
        """
    )

    try:
        
        mail.send(user_msg)
        mail.send(service_expert_msg)
        flash(f"Service Expert has confirmed the request, and notifications have been sent. {points_increase} points added to {service_expert.username}.", "success")
    except Exception as e:
        flash(f"Error sending email: {str(e)}", "danger")

    whatsapp_msg_to_user = f"""
Hello {user.username},

The service_expert {service_expert.username} has confirmed your request. You can now proceed with the task. 

Service Expert's Name: {service_expert.username}
Service Expert's Location: {service_expert.address_service_experts}
Service Expert's phone number: {service_expert.phone_service_experts}
Service Expert's Fixed Visit Charge: {service_expert.hourly_charge}

A fixed visit charge will be collected. Additional charges may apply after checking the actual work at your home.

Live Location: {service_expert_live_location_url}

Best Regards,
The SkillServeX Team 🤝
    """
    whatsapp_msg_to_service_expert = f"""
Hello {service_expert.username},

You have confirmed the service_expert request from {user.username}. 

User's Name: {user.username}
User's Address: {user.address}
User's phone number: {user.phone}
User's Location on Map: {user_map_url}

You have earned {points_increase} points for confirming this request.

Best Regards,
The SkillServeX Team 🤝
    """

    
    send_whatsapp_notification(user.phone, whatsapp_msg_to_user)

    
    send_whatsapp_notification(service_expert.phone_service_experts, whatsapp_msg_to_service_expert)

    return redirect(url_for('service_expert_requests'))

@app.route('/reject_request/<token>', methods=['GET'])
def reject_request(token):
    request = ServiceExpertRequest.query.filter_by(token=token, status='pending').first()

    if not request:
        flash("Invalid or expired token.", "danger")
        return redirect(url_for('home'))

    
    request.status = 'rejected'
    request.confirmed_at = datetime.now()
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    user = User.query.get(request.user_id)
    service_expert = User.query.get(request.service_expert_id)

    msg = Message('Service Expert Request Rejected',
                  recipients=[user.email],
                  body=f"""
Hello {user.username},

Unfortunately, the service_expert {service_expert.username} has rejected your request.

Best Regards,
The SkillServeX Team 🤝
                  """)

    try:
        mail.send(msg)
        flash("Service Expert has rejected the request.", "danger")
    except Exception as e:
        flash(f"Error sending email: {str(e)}", "danger")

    whatsapp_msg_to_user = f"""
Hello {user.username},

Unfortunately, the service_expert {service_expert.username} has rejected your request.

Best Regards,
The SkillServeX Team 🤝
    """
    send_whatsapp_notification(user.phone, whatsapp_msg_to_user)

    return redirect(url_for('home'))

class ServiceExpertRequest(db.Model):
    __tablename__ = 'service_expert_requests'
    confirmed_at = db.Column(db.DateTime, nullable=True) 
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  
    service_expert_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  
    token = db.Column(db.String(16), nullable=False, unique=True)  
    status = db.Column(db.String(10), default='pending', nullable=False)  
    created_at = db.Column(db.DateTime, default=datetime.utcnow)  
    user_pin = db.Column(db.Integer, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    skill = db.Column(db.String(100))
    user = db.relationship('User', foreign_keys=[user_id])
    service_expert = db.relationship('User', foreign_keys=[service_expert_id])
    description = db.Column(db.Text, nullable=True)
    def __repr__(self):
        return f"<ServiceExpertRequest id={self.id} user_id={self.user_id} service_expert_id={self.service_expert_id} status={self.status}>"
    
@app.route('/')
@login_required
def home():
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    user = current_user

    all_groups = Group.query.order_by(func.random()).limit(3).all()
    users = User.query.all()
    groupss = Group.query.join(GroupMembership).filter(
        GroupMembership.user_id == current_user.id
    ).filter(
        GroupMembership.is_admin == False
    ).all()

    user_address = user.address
    if not user_address:
        if user.user_type == 'service_experts':
            flash(
                "Your address is missing or invalid. Please update it in your profile. As a service_expertser, you won't be able to see service_experts profiles. If you need service_expert, please login with a normal user account.",
                "danger"
            )
        else:
            flash(
                'Your address is missing or invalid. Please update it in your profile. Click <a href="/edit_profile">here</a> to update your address.',
                "danger"
            )
        return render_template(
            'home.html', 
            unread_count=unread_count, 
            notifications=notifications, 
            user=user, 
            groups=all_groups, 
            users=users, 
            groupss=groupss,
            service_expert_profiles=[],
            service_expert_profiles_time_filtered=[],
            service_expert_profiles_no_time=[],
            all_service_expert_profiles=[]
        )

    print(f"Fetching location for user address: {user_address}")  
    user_coords = geocode_with_retry(user_address)
    if not user_coords:
        flash("Unable to fetch your location. Please ensure your address is valid.", "danger")
        return render_template(
            'home.html', 
            unread_count=unread_count, 
            notifications=notifications, 
            user=user, 
            groups=all_groups, 
            users=users, 
            groupss=groupss,
            service_expert_profiles=[],
            service_expert_profiles_time_filtered=[],
            service_expert_profiles_no_time=[],
            all_service_expert_profiles=[]
        )

    current_day = datetime.now().strftime('%A').lower()  
    current_time = datetime.now().strftime('%H:%M')
    current_time_obj = datetime.strptime(current_time, '%H:%M')

    print(f"Current Day: {current_day}, Current Time: {current_time}")  

    service_experts = User.query.filter_by(user_type='service_experts').all()

    service_expert_profiles_time_filtered = []
    for service_expert in service_experts:
        service_expert_address = service_expert.address_service_experts
        if not service_expert_address:
            continue  
        service_expert_coords = geocode_with_retry(service_expert_address)
        if not service_expert_coords:
            continue
        distance = geodesic(user_coords, service_expert_coords).km
        if distance > 5:  
            continue

        if service_expert.availability_schedule:
            schedule = json.loads(service_expert.availability_schedule)
            if current_day in [day.lower() for day in schedule.get('days', [])]:
                start_time = datetime.strptime(schedule['start_time'], '%H:%M')
                end_time = datetime.strptime(schedule['end_time'], '%H:%M')
                if end_time < start_time:
                    end_time += timedelta(days=1)
                if start_time <= current_time_obj <= end_time:
                    request = ServiceExpertRequest.query.filter_by(user_id=user.id, service_expert_id=service_expert.id).order_by(ServiceExpertRequest.id.desc()).first()
                    if request:
                        if request.status == 'confirmed':
                            request_status = "Confirmed"
                            show_button = False
                        elif request.status == 'rejected':
                            request_status = "Rejected"
                            show_button = True
                        elif request.status == 'cancel':
                            request_status = "Canceled"
                            show_button = True
                        elif request.status == 'completed':
                            request_status = "Completed"
                            show_button = True
                        else:
                            request_status = "Pending"
                            show_button = False
                    else:
                        request_status = "Not Requested"
                        show_button = True

                    service_expert_profiles_time_filtered.append({
                        "id": service_expert.id,
                        "username": service_expert.username,
                        "skills": json.loads(service_expert.skills),
                        "distance": round(distance, 2),
                        "availability": f"{schedule['start_time']} - {schedule['end_time']}",
                        "status": request_status,
                        "show_button": show_button,
                        "address": service_expert.address_service_experts,
                        "hourly_charge": service_expert.hourly_charge
                    })

    service_expert_profiles_no_time = []
    for service_expert in service_experts:
        service_expert_address = service_expert.address_service_experts
        if not service_expert_address:
            continue  
        service_expert_coords = geocode_with_retry(service_expert_address)
        if not service_expert_coords:
            continue
        distance = geodesic(user_coords, service_expert_coords).km
        if distance > 5:  
            continue

        request = ServiceExpertRequest.query.filter_by(user_id=user.id, service_expert_id=service_expert.id).order_by(ServiceExpertRequest.id.desc()).first()
        if request:
            if request.status == 'confirmed':
                request_status = "Confirmed"
                show_button = False
            elif request.status == 'rejected':
                request_status = "Rejected"
                show_button = True
            elif request.status == 'cancel':
                request_status = "Canceled"
                show_button = True
            elif request.status == 'completed':
                request_status = "Completed"
                show_button = True
            else:
                request_status = "Pending"
                show_button = False
        else:
            request_status = "Not Requested"
            show_button = True

        service_expert_profiles_no_time.append({
            "id": service_expert.id,
            "username": service_expert.username,
            "skills": json.loads(service_expert.skills),
            "distance": round(distance, 2),
            "status": request_status,
            "show_button": show_button,
            "address": service_expert.address_service_experts,
            "hourly_charge": service_expert.hourly_charge
        })

    all_service_expert_profiles = []
    for service_expert in service_experts:
        service_expert_skills = json.loads(service_expert.skills) if service_expert.skills else []
        all_service_expert_profiles.append({
            "id": service_expert.id,
            "username": service_expert.username,
            "skills": service_expert_skills,
            "distance": "N/A",
            "address": service_expert.address_service_experts,
            "hourly_charge": service_expert.hourly_charge
        })

    return render_template(
        'home.html',
        unread_count=unread_count,
        notifications=notifications,
        user=user,
        groups=all_groups,
        users=users,
        groupss=groupss,
        service_expert_profiles_time_filtered=service_expert_profiles_time_filtered,  
        service_expert_profiles_no_time=service_expert_profiles_no_time,
        all_service_expert_profiles=all_service_expert_profiles
    )

@app.route('/service_expert_profiles_filter', methods=['GET'])
@login_required
def service_expert_profiles_filter():
    selected_skills = request.args.getlist('skills')
    user = current_user

    user_address = user.address
    if not user_address:
        return jsonify({'error': 'User address missing'}), 400
    user_coords = geocode_with_retry(user_address)
    if not user_coords:
        return jsonify({'error': 'User location not found'}), 400

    service_experts = User.query.filter_by(user_type='service_experts').all()
    service_expert_profiles = []

    for service_expert in service_experts:
        service_expert_address = service_expert.address_service_experts
        if not service_expert_address:
            continue

        service_expert_coords = geocode_with_retry(service_expert_address)
        if not service_expert_coords:
            continue

        distance = geodesic(user_coords, service_expert_coords).km
        if distance > 5:
            continue
        service_expert_skills = json.loads(service_expert.skills) if service_expert.skills else []
        if not set(selected_skills).issubset(set(service_expert_skills)):
            continue
        service_expert_profiles.append({
            "id": service_expert.id,
            "username": service_expert.username,
            "skills": service_expert_skills,
            "distance": round(distance, 2),
            "hourly_charge": service_expert.hourly_charge,
            "address": service_expert.address_service_experts
        })

    return jsonify(service_expert_profiles)

@app.route('/request_service_experts', methods=['POST'])
@login_required
def request_service_experts():
    data = request.get_json()
    selected_skill = data.get('skill')
    issue_description = data.get('description', '').strip()
    if not selected_skill:
        return jsonify({'error': 'No skill selected'}), 400

    selected_skill = selected_skill.lower().strip()
    user = current_user
    user_address = user.address
    if not user_address:
        return jsonify({'error': 'User address missing'}), 400

    user_coords = geocode_with_retry(user_address)
    if not user_coords:
        return jsonify({'error': 'User location not found'}), 400

    service_experts = User.query.filter_by(user_type='service_experts').all()
    available_service_experts = []

    for service_expert in service_experts:
        service_expert_address = service_expert.address_service_experts
        if not service_expert_address:
            continue

        service_expert_coords = geocode_with_retry(service_expert_address)
        if not service_expert_coords:
            continue

        distance = geodesic(user_coords, service_expert_coords).km
        if distance > 5:
            continue

        if service_expert.skills:
            try:
                service_expert_skills = json.loads(service_expert.skills)
                service_expert_skills = [skill.lower().strip() for skill in service_expert_skills]
            except Exception as e:
                print(f"Error decoding skills for service_expert {service_expert.id}: {e}")
                continue
        else:
            service_expert_skills = []

        if selected_skill not in service_expert_skills:
            continue

        available_service_experts.append(service_expert)

    print(f"Available service_experts for skill '{selected_skill}': {len(available_service_experts)}")
    for service_expert in available_service_experts:
        existing = ServiceExpertRequest.query.filter_by(
            user_id=user.id,
            service_expert_id=service_expert.id,
            skill=selected_skill,
            status='pending'
        ).first()

        if not existing:
            try:
                new_request = ServiceExpertRequest(
                    user_id=user.id,
                    service_expert_id=service_expert.id,
                    skill=selected_skill,
                    status='pending',
                    timestamp=datetime.utcnow(),
                    token=secrets.token_hex(8),
                    description=issue_description
                )
                db.session.add(new_request)
            except Exception as e:
                print(f"Error creating request: {e}")
                db.session.rollback()
                continue

        room = f'service_expert_{service_expert.id}'
        socketio.emit('new_service_experts_request', {
            'user_id': user.id,
            'skill': selected_skill,
            'username': user.username,
            'address': user.address,
            'description': issue_description,
            'message': f"New {selected_skill} job request from {user.username} at {user.address}. Issue: {data.get('description', 'No details provided')}. Please respond if interested."
        }, room=room)
        print(f"Emitted new_service_experts_request to {room}")

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Commit failed: {e}")
        return jsonify({'error': 'Failed to send requests'}), 500

    return jsonify({'message': 'Request sent to available Service Expert', 'available_count': len(available_service_experts)})

@socketio.on('join')
def on_join(data):
    user_type = data.get('user_type')
    user_id = data.get('user_id')

    if user_type == 'service_experts':
        room = f'service_expert_{user_id}'
        join_room(room)
        join_room('all_service_experts')
        print(f"Service Expert {user_id} joined room {room}")
    elif user_type == 'user':
        room = f'user_{user_id}'
        join_room(room)
        print(f"User {user_id} joined room {room}")

@socketio.on('accept_request')
def handle_accept_request(data):
    service_expert_id = data.get('service_expert_id')
    user_id = data.get('user_id')
    skill = data.get('skill')

    print(f"Received accept_request from service_expert_id={service_expert_id} for user_id={user_id} and skill={skill}")

    accepted_service_expert = User.query.get(service_expert_id)
    user = User.query.get(user_id)

    if not accepted_service_expert:
        print(f"❌ Service Expert with ID {service_expert_id} not found.")
        return
    if not user:
        print(f"❌ User with ID {user_id} not found.")
        return
    request_obj = ServiceExpertRequest.query.filter_by(user_id=user_id, service_expert_id=service_expert_id, status='pending').first()
    other_pending_requests = ServiceExpertRequest.query.filter(
        ServiceExpertRequest.user_id == user_id,
        ServiceExpertRequest.skill == skill,
        ServiceExpertRequest.status == 'pending',
        ServiceExpertRequest.service_expert_id != service_expert_id
    ).all()

    for other_req in other_pending_requests:
        db.session.delete(other_req)

    if not request_obj:
        print("❌ No pending request found for this user-service_expert combo.")
        return
    confirmation_pin = random.randint(1000, 9999)
    request_obj.user_pin = confirmation_pin
    request_obj.status = 'confirmed'

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    print(f"✅ Request confirmed. PIN: {confirmation_pin}")
    msg = Message(
        subject=f"{skill} Request Accepted",
        recipients=[user.email],
        body=f"""Hello {user.username},

Your {skill} request has been accepted by {accepted_service_expert.username}.

Service Expert Details:
Name: {accepted_service_expert.username}
Address: {accepted_service_expert.address_service_experts}
Fixed Visit Charge: ₹{accepted_service_expert.hourly_charge}

A fixed visit charge will be collected. Additional charges may apply after checking the actual work at your home.

Your 4-digit confirmation PIN is: {confirmation_pin}

Please keep this PIN safe for verification purposes.

Thanks,
Team Support"""
    )
    try:
        mail.send(msg)
        print("📧 Email sent to user.")
    except Exception as e:
        print("❌ Failed to send email:", e)
    
    whatsapp_msg_to_user = f"""
Hello {user.username},

Your {skill} request has been accepted by {accepted_service_expert.username}.

Service Expert Details:
Name: {accepted_service_expert.username}
Location: {accepted_service_expert.address_service_experts}
Phone: {accepted_service_expert.phone_service_experts}
Fixed Visit Charge: ₹{accepted_service_expert.hourly_charge}

A fixed visit charge will be collected. Additional charges may apply after checking the actual work at your home.

Your Confirmation PIN: {confirmation_pin}

Best Regards,
The SkillServeX Team
    """

    send_whatsapp_notification(user.phone, whatsapp_msg_to_user)
    socketio.emit('request_accepted', {
        'service_expert_id': service_expert_id,
        'message': f"{accepted_service_expert.username} has accepted your {skill} request.",
        'redirect_url': url_for('my_requests'),
        'service_expert_profile': {
            'id': accepted_service_expert.id,
            'username': accepted_service_expert.username,
            'address': accepted_service_expert.address_service_experts,
            'hourly_charge': accepted_service_expert.hourly_charge,
            'confirmation_pin': confirmation_pin
        }
    }, room=f'user_{user_id}')

    redirect_url = url_for('service_expert_requests')
    print("🔁 Redirect URL for service_expert:", redirect_url)

    socketio.emit('service_expert_accept_confirm', {
        'message': f"You have accepted the {skill} request.",
        'redirect_url': redirect_url
    }, room=f'service_expert_{service_expert_id}')

    socketio.emit('remove_service_experts_request', {
        'message': f"The {skill} request has been accepted by another Service Expert.",
        'user_id': user_id,
        'skill': skill
    }, room='all_service_experts')

@app.route('/cancel_service_experts_request', methods=['POST'])
@login_required
def cancel_service_experts_request():
    data = request.get_json()
    user_id = data.get('user_id')

    if not user_id:
        return jsonify({'message': 'Invalid user ID'}), 400

    pending_requests = ServiceExpertRequest.query.filter_by(user_id=user_id, status='pending').all()

    if not pending_requests:
        return jsonify({'message': 'No pending requests to cancel.'}), 200

    for req in pending_requests:
        skill = req.skill
        db.session.delete(req)
    other_pending_requests = ServiceExpertRequest.query.filter(
        ServiceExpertRequest.user_id == user_id,
        ServiceExpertRequest.skill == skill,
        ServiceExpertRequest.status == 'pending',
        ServiceExpertRequest.service_expert_id != current_user.id
    ).all()

    for other_req in other_pending_requests:
        db.session.delete(other_req)

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')
    socketio.emit('remove_service_experts_request', {
        'user_id': user_id,
        'skill': skill
    }, room='all_service_experts')

    return jsonify({'message': 'Service Expert request cancelled successfully.'}), 200
class Rating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rated_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    
    user = db.relationship('User', foreign_keys=[user_id])
    rated_user = db.relationship('User', foreign_keys=[rated_user_id])

    def __init__(self, user_id, rated_user_id, rating):
        self.user_id = user_id
        self.rated_user_id = rated_user_id
        self.rating = rating

@app.route('/rate_user/<int:user_id>', methods=['POST'])
@login_required
def rate_user(user_id):
    current_user_id = current_user.id

    existing_rating = Rating.query.filter_by(user_id=current_user_id, rated_user_id=user_id).first()
    if existing_rating:
        if request.is_json:
            return jsonify(success=False, message="You have already rated this user."), 400
        flash("You have already rated this user.", "warning")
        return redirect(url_for('my_requests'))

    if request.is_json:
        data = request.get_json()
        try:
            rating_value = int(data.get('rating'))
        except (ValueError, TypeError):
            return jsonify(success=False, message="Invalid rating provided."), 400
    else:
        try:
            rating_value = int(request.form.get('rating'))
        except (ValueError, TypeError):
            flash("Invalid rating provided.", "danger")
            return redirect(url_for('my_requests'))

    new_rating = Rating(user_id=current_user_id, rated_user_id=user_id, rating=rating_value)
    try:
        db.session.add(new_rating)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        ratings = Rating.query.filter_by(rated_user_id=user_id).all()
        avg_rating = sum(r.rating for r in ratings) / len(ratings)
        
        rated_user = User.query.get(user_id)
        rated_user.avg_rating = avg_rating
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        if request.is_json:
            return jsonify(success=True, message="Rating submitted successfully!")
        flash("Rating submitted successfully.", "success")
    except Exception as e:
        db.session.rollback()
        if request.is_json:
            return jsonify(success=False, message="Error submitting rating: " + str(e)), 500
        flash("Error submitting rating: " + str(e), "danger")
    return redirect(url_for('my_requests'))

otp_storage = {}

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            flash('Please enter a valid email address.', 'danger')
            return redirect(request.url)

        existing_user_email = User.query.filter_by(email=email).first()
        if existing_user_email:
            flash('Email is already registered. Please use a different email.', 'danger')
            return redirect(request.url)

        existing_user_username = User.query.filter_by(username=username).first()
        if existing_user_username:
            flash('Username is already taken. Please choose a different username.', 'danger')
            return redirect(request.url)

        password_pattern = r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$'
        if not re.match(password_pattern, password):
            flash('Your password must be at least 8 characters long, contain at least one uppercase letter, one lowercase letter, one digit, and one special character.', 'danger')
            return redirect(request.url)

        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        new_user = User(
            username=username,
            email=email,
            password=hashed_password
        )
        db.session.add(new_user)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))

    unread_count = 0
    notifications = []
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()

    return render_template('register.html', unread_count=unread_count, notifications=notifications)

@app.route('/send_otp', methods=['POST'])
def send_otp():
    email = request.json['email']
    otp = random.randint(100000, 999999)
    otp_storage[email] = otp 
    print(f"Sending OTP {otp} to {email}") 

    msg = Message('Your OTP Code', recipients=[email])
    msg.body = f'Your OTP is {otp}. It is valid for the next 10 minutes.'
    mail.send(msg)

    return jsonify({"message": "OTP sent to your email."}), 200

@app.route('/validate_otp', methods=['POST'])
def validate_otp():
    email = request.json['email']
    otp = request.json['otp']

    if otp_storage.get(email) == int(otp):
        del otp_storage[email]  
        return jsonify({"message": "OTP validated successfully!"}), 200
    else:
        return jsonify({"message": "Invalid OTP."}), 400

@app.errorhandler(Exception)
def handle_error(error):
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = []

    app.logger.error(f"Error occurred: {error}")

    return render_template(
        'error.html', 
        unread_count=unread_count, 
        notifications=notifications
    ), 500 

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if user:
            if user.active_session and user.active_session != request.remote_addr:
                send_login_notification(user, request.remote_addr)
                flash('You are already logged in from another device. Please check your email for details.', 'danger')
                return redirect(request.url)

            try:
                if bcrypt.check_password_hash(user.password, password):
                    user.active_session = request.remote_addr 
                    try:
                        db.session.commit()
                    except Exception as e:
                        db.session.rollback()
                        flash(f'An error occurred: {str(e)}', 'danger')
                    login_user(user)
                    send_login_notification(user, request.remote_addr)
                    flash('Logged in successfully, Please complete your profile to continue.', 'success')
                    return redirect(url_for('edit_profile'))
                else:
                    flash('Login failed. Check email and password.', 'danger')
            except ValueError as e:
                flash("There was an issue with your password. Please try resetting your password.", "danger")
                print(f"Password hash error: {e}")
        else:
            flash('Login failed. Check email and password.', 'danger')

    unread_count = 0
    notifications = []
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()

    return render_template('login.html', unread_count=unread_count, notifications=notifications)

def send_login_notification(user, remote_addr):
    msg = Message(
        subject="New Login Notification on SkillServeX!",
        recipients=[user.email],
        body=(
            f"Hello {user.username},\n\n"
            f"You have logged in to your SkillServeX account from a new device.\n\n"
            f"IP Address: {remote_addr}\n\n"
            "If this was not you, please change your password immediately and contact support.\n\n"
            "Thank you for being a part of SkillServeX.\n\n"
            "Best Regards,\n"
            "The SkillServeX Team 🤝"
        )
    )
    mail.send(msg)
    
    new_notification = Notification(
        user_id=user.id,
        sender_id=user.id,  
        notification_type="login_alert",
        is_read=False
    )
    db.session.add(new_notification)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

@app.route('/logout')
@login_required
def logout():
    current_user.active_session = None  
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')
    logout_user()
    flash('You have been logged out.', 'info')
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = []

    return redirect(url_for('login', unread_count=unread_count, notifications=notifications))

@app.before_request
def check_active_session():
    if current_user.is_authenticated:
        if current_user.active_session and current_user.active_session != request.remote_addr:
            logout_user()  
            flash('You have been logged out due to login from another device.', 'warning')
            return redirect(url_for('login'))

app.config['UPLOAD_FOLDER'] = 'uploads/'  
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx', 'mp3', 'mp4', 'avi', 'mkv', 'txt'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

from random import randint

@app.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        
        if not bcrypt.check_password_hash(current_user.password, current_password):
            flash('Current password is incorrect.', 'danger')
            return redirect(request.url)
        
        hashed_new_password = bcrypt.generate_password_hash(new_password).decode('utf-8')
        current_user.password = hashed_new_password
        
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        flash('Password changed successfully!', 'success')
        return redirect(url_for('profile', user_id=current_user.id)) 
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return render_template('change_password.html', unread_count=unread_count, notifications=notifications)

@app.errorhandler(404)
def page_not_found(e):
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 
    
    return render_template('404.html', unread_count=unread_count, notifications=notifications), 404

ADMIN_EMAIL = 'soch@factory.com'
ADMIN_PASSWORD = 'soch@6708'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials!', 'danger')

    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 

    return render_template('admin_login.html', unread_count=unread_count, notifications=notifications)

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    users = User.query.all()
    groups = Group.query.all() 
    pending_subscriptions = Subscription.query.all()

    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 

    return render_template('admin_dashboard.html', 
                           users=users,
                           groups=groups,
                           unread_count=unread_count, 
                           notifications=notifications, 
                           subscriptions=pending_subscriptions)

@app.route('/delete_groups/<int:group_id>', methods=['POST'])
def delete_groups(group_id):
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    group = Group.query.get(group_id)
    
    if group:
        try:

            group_memberships = GroupMembership.query.filter_by(group_id=group.id).all()
            for membership in group_memberships:
                db.session.delete(membership)

            group_messages = GroupMessage.query.filter_by(group_id=group.id).all()
            for message in group_messages:
                db.session.delete(message)

            db.session.delete(group)
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                flash(f'An error occurred: {str(e)}', 'danger')
            
            flash('Group deleted successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
    else:
        flash('Group not found.', 'danger')

    return redirect(url_for('admin_dashboard'))

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())

    def __repr__(self):
        return f'<Post {self.title}>'

@app.route('/create_post', methods=['POST'])
def create_post():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    title = request.form['title']
    description = request.form['description']

    new_post = Post(title=title, description=description)
    db.session.add(new_post)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')
    flash('Post created successfully!', 'success')

    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 

    return redirect(url_for('admin_dashboard', unread_count=unread_count, notifications=notifications))

@app.route('/delete_post/<int:post_id>', methods=['POST'])
def delete_post(post_id):
    if 'admin_logged_in' not in session:
        flash('You are not authorized to delete this post.', 'danger')
        return redirect(url_for('posts'))  

    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')
    flash('Post deleted successfully!', 'success')
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 
    return redirect(url_for('posts', unread_count=unread_count, notifications=notifications))

@app.route('/posts')
def posts():
    all_posts = Post.query.all()
    
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 
    
    return render_template('posts.html', posts=all_posts, unread_count=unread_count, notifications=notifications)

@app.route('/delete_user/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    try:

        user = User.query.get(user_id)
        if user:
            db.session.delete(user) 
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                flash(f'An error occurred: {str(e)}', 'danger')
            flash('User deleted successfully!', 'success')
        else:
            flash('User not found!', 'error')

    except Exception as e:
        db.session.rollback()  
        flash('Error occurred while deleting the user: {}'.format(e), 'error')
    
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return redirect(url_for('admin_dashboard', unread_count=unread_count, notifications=notifications))

@app.route('/faq')
def faq():
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 

    return render_template('faq.html', unread_count=unread_count, notifications=notifications)

@app.route('/about')
def about():
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 

    return render_template('about.html', unread_count=unread_count, notifications=notifications)

class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())

    sender = db.relationship('User', foreign_keys=[sender_id])
    receiver = db.relationship('User', foreign_keys=[receiver_id])

class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False) 
    message_id = db.Column(db.Integer, db.ForeignKey('chat_message.id'), nullable=True)  
    notification_type = db.Column(db.String(50), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    resource_id = db.Column(db.Integer, nullable=True)
    user = db.relationship('User', foreign_keys=[user_id])
    sender = db.relationship('User', foreign_keys=[sender_id])
    message = db.relationship('ChatMessage')
    msg = db.Column(db.String(255))
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@app.route('/chat/<int:user_id>', methods=['GET'])
@login_required
def chat(user_id):
    other_user = User.query.get(user_id)
    if not current_user.is_following(other_user) or not other_user.is_following(current_user):
        flash('You can only chat with users who have followed you back.', 'warning')
        return redirect(url_for('user_profile', user_id=user_id))
    messages = ChatMessage.query.filter( 
        (ChatMessage.sender_id == current_user.id) & (ChatMessage.receiver_id == user_id) |
        (ChatMessage.sender_id == user_id) & (ChatMessage.receiver_id == current_user.id)
    ).order_by(ChatMessage.timestamp).all()

    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    timezone_offset = timedelta(hours=5, minutes=30)
    for message in messages:
        message.local_timestamp = message.timestamp + timezone_offset

    return render_template('chat.html', other_user=other_user, messages=messages, unread_count=unread_count, notifications=notifications)

@app.route('/chat_updates/<int:user_id>', methods=['GET'])
@login_required
def chat_updates(user_id):
    last_message_id = request.args.get('last_message_id', type=int, default=0)

    new_messages = ChatMessage.query.filter(
        (
            (ChatMessage.sender_id == user_id) & (ChatMessage.receiver_id == current_user.id) |
            (ChatMessage.sender_id == current_user.id) & (ChatMessage.receiver_id == user_id)
        ) & (ChatMessage.id > last_message_id)
    ).order_by(ChatMessage.timestamp).all()

    timezone_offset = timedelta(hours=5, minutes=30)
    messages_data = []
    for message in new_messages:
        messages_data.append({
            'id': message.id,
            'sender_id': message.sender_id,
            'sender_username': message.sender.username,
            'content': message.content,
            'timestamp': (message.timestamp + timezone_offset).strftime('%Y-%m-%d %H:%M:%S')
        })

    return jsonify(messages_data)

@app.route('/send_email', methods=['POST'])
def send_email():
    subject = request.form['subject']
    message = request.form['message']
    
    users = User.query.all()

    for user in users:
        msg = Message(subject=subject,
                      sender='multimosaic.help@gmail.com',  
                      recipients=[user.email])
        msg.body = message
        try:
            mail.send(msg) 
        except Exception as e:
            flash(f"Failed to send email to {user.email}: {str(e)}", "danger")
            continue

    flash("Emails sent successfully!", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/send_message/<int:user_id>', methods=['POST'], endpoint='send_chat_message')
@login_required
def send_message(user_id):
    content = request.form['message']
    
    message = ChatMessage(sender_id=current_user.id, receiver_id=user_id, content=content)
    db.session.add(message)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    last_notification = Notification.query.filter_by(user_id=user_id, sender_id=current_user.id, notification_type='chat_message').order_by(Notification.id.desc()).first()

    if not last_notification or last_notification.created_at < datetime.utcnow() - timedelta(hours=1):
        notification = Notification(
            user_id=user_id, 
            sender_id=current_user.id, 
            message_id=message.id,           
            notification_type='chat_message'
        )
        db.session.add(notification)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        send_chat_notification(user_id, current_user.username, content)

    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return redirect(url_for('chat', user_id=user_id, unread_count=unread_count, notifications=notifications))

def send_chat_notification(receiver_user_id, sender_username, message_content):
    receiver = User.query.get(receiver_user_id)
    if receiver and receiver.email:
        chat_link = url_for('chat', user_id=current_user.id, _external=True)
        
        msg = Message(
            subject=f"You have a new message from {sender_username}!",
            recipients=[receiver.email],
            body=(
                f"Dear User,\n\n"
                f"You have received a new message from {sender_username} on SkillServeX! ✉️\n\n"
                f"Message Content: {message_content}\n\n"
                f"You can view and reply to the message by clicking here: {chat_link}\n\n"
                "Feel free to reply and connect!\n\n"
                "Thank you for being a part of our community.\n\n"
                "Best Regards,\n"
                "The SkillServeX Team 🤝"
            )
        )
        mail.send(msg)

@app.route('/notifications', methods=['GET'])
@login_required
def notifications():
    user_notifications = Notification.query.filter_by(user_id=current_user.id).all()

    for notification in user_notifications:
        notification.is_read = True

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    user_ids = set()
    messages = ChatMessage.query.filter( 
        (ChatMessage.sender_id == current_user.id) | (ChatMessage.receiver_id == current_user.id)
    ).all()

    for message in messages:
        if message.sender_id != current_user.id:
            user_ids.add(message.sender_id)
        else:
            user_ids.add(message.receiver_id)

    unique_users = User.query.filter(User.id.in_(user_ids)).all()

    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()

    notifications_list = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()

    return render_template('notifications.html', user_notifications=user_notifications, unique_users=unique_users, unread_count=unread_count, notifications=notifications_list)

@app.route('/delete_chat/<int:user_id>', methods=['POST'])
@login_required
def delete_chat(user_id):
    messages_to_delete = ChatMessage.query.filter(
        ((ChatMessage.sender_id == current_user.id) & (ChatMessage.receiver_id == user_id)) |
        ((ChatMessage.sender_id == user_id) & (ChatMessage.receiver_id == current_user.id))
    ).all()

    for message in messages_to_delete:
        Notification.query.filter_by(message_id=message.id).delete()

        db.session.delete(message)

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    flash('Chat deleted successfully.', 'success')
    return redirect(url_for('notifications'))

@app.route('/delete_all_notifications', methods=['POST'])
@login_required
def delete_all_notifications():
    notifications = Notification.query.filter_by(user_id=current_user.id).all()

    for notification in notifications:
        db.session.delete(notification)

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')

    flash('All notifications have been deleted.', 'success')

    return redirect(url_for('notifications'))

@app.route('/users')
@login_required 
def users_list():
    users = User.query.all()
    
    followed_users = []
    if current_user.is_authenticated:
        followed_users = current_user.followed.all()  
    
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return render_template('users_list.html', users=users, followed_users=followed_users, unread_count=unread_count, notifications=notifications)

from flask import redirect, url_for, json
from flask_login import current_user, login_required

@app.route('/follow/<int:user_id>', methods=['POST'])
@login_required
def follow_user(user_id):
    user_to_follow = User.query.get(user_id)
    if not user_to_follow:
        return jsonify({"error": "User not found."}), 404

    if current_user.is_following(user_to_follow):
        return jsonify({"message": "You are already following this user."}), 200

    current_user.follow(user_to_follow)

    try:
        notification = Notification(
            user_id=user_id,               
            sender_id=current_user.id,     
            message_id=None,                
            notification_type='follow',    
            is_read=False                   
        )
        db.session.add(notification)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        send_follow_notification(user_to_follow.email, current_user.username, current_user.id)

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500  

    return redirect(url_for('user_profile', user_id=user_id))

def send_follow_notification(to_email, follower_username, follower_user_id):
    follower_profile_link = url_for('user_profile', user_id=follower_user_id, _external=True)
    msg = Message(
        subject=f"You have a new follower: {follower_username}!",
        recipients=[to_email],
        body=(
            f"Dear User,\n\n"
            f"We are excited to inform you that {follower_username} has started following you on SkillServeX! 🎉\n\n"
            f"You can view their profile here: {follower_profile_link}\n\n"
            "Feel free to connect and explore more!\n\n"
            "Thank you for being a part of our community.\n\n"
            "Best Regards,\n"
            "The SkillServeX Team 🤝"
        )
    )
    mail.send(msg)

@app.route('/unfollow/<int:user_id>', methods=['POST'])
@login_required
def unfollow_user(user_id):
    user = User.query.get_or_404(user_id)
    if user is not current_user:
        current_user.unfollow(user)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
    return redirect(url_for('user_profile', user_id=user.id))

@app.route('/followers/<int:user_id>')
@login_required
def followers(user_id):
    user = User.query.get_or_404(user_id)
    followers = user.followers.all()  
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return render_template('followers_list.html', user=user, followers=followers, unread_count=unread_count, notifications=notifications)

@app.route('/following/<int:user_id>')
@login_required
def following(user_id):
    user = User.query.get_or_404(user_id)
    following = user.followed.all() 
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return render_template('following_list.html', user=user, following=following, unread_count=unread_count, notifications=notifications)

@app.route('/verify_account')
@login_required
def verify_account():
    if current_user.is_verified:
        flash('Your account is already verified!', 'info')
        return redirect(url_for('profile', user_id=current_user.id))
    
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return render_template('verify_account.html', user=current_user, otp_sent=False, unread_count=unread_count, notifications=notifications)

@app.route('/send_otps', methods=['POST'])
@login_required
def send_otps():
    email = request.form['email']
    otp = random.randint(100000, 999999) 
    session['otp'] = otp 
    
    msg = Message('Your OTP Code', sender='multimosaic.help@gmail.com', recipients=[email])
    msg.body = f'Your OTP code is {otp}. It is valid for 10 minutes.'
    mail.send(msg)
    
    flash('An OTP has been sent to your email.', 'info')
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    return render_template('verify_account.html', user=current_user, otp_sent=True, unread_count=unread_count, notifications=notifications)

@app.route('/verify_otps', methods=['POST'])
@login_required
def verify_otps():
    otp_entered = request.form['otp']
    if 'otp' in session and str(session['otp']) == otp_entered:
        current_user.is_verified = True
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        session.pop('otp', None)

        flash('Your account has been successfully verified!', 'success')

        return redirect(url_for('profile', user_id=current_user.id)) 
    else:
        flash('Invalid OTP. Please try again.', 'danger')
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
        return render_template('verify_account.html', user=current_user, otp_sent=True, unread_count=unread_count, notifications=notifications)

class OTP(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    otp_code = db.Column(db.String(6), nullable=False)
    expiration = db.Column(db.DateTime, nullable=False)
    is_used = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    @staticmethod
    def generate_otp(user):
        otp_code = f"{random.randint(100000, 999999)}"
        expiration = datetime.utcnow() + timedelta(minutes=10)
        otp = OTP(otp_code=otp_code, expiration=expiration, user_id=user.id)
        db.session.add(otp)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        return otp_code

@app.route('/forgot_password')
def forgot_password():
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 
    return render_template('forgot_password.html', unread_count=unread_count, notifications=notifications)

@app.route('/sends_otp', methods=['POST'])
def sends_otp():
    email = request.form.get('email')
    user = User.query.filter_by(email=email).first()

    if not user:
        flash("No account found with that email. Please register first.")
        return redirect(url_for('forgot_password'))

    otp_code = OTP.generate_otp(user)
    msg = Message("Your OTP for Password Reset", recipients=[user.email])
    msg.body = f"Your OTP code is {otp_code}. It is valid for 10 minutes."
    mail.send(msg)

    flash("An OTP has been sent to your email.")
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 
    return render_template('forgot_password.html', email=email, show_otp_form=True, unread_count=unread_count, notifications=notifications)

@app.route('/verifys_otp', methods=['POST'])
def verifys_otp():
    email = request.form.get('email')
    entered_otp = request.form.get('otp')
    user = User.query.filter_by(email=email).first()

    otp_record = OTP.query.filter_by(user_id=user.id, otp_code=entered_otp, is_used=False).first()

    if not otp_record or otp_record.expiration < datetime.utcnow():
        flash("Invalid or expired OTP. Please try again.")
        return redirect(url_for('forgot_password'))

    otp_record.is_used = True
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'An error occurred: {str(e)}', 'danger')
    flash("OTP verified! Please enter your new password.")
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(10).all()
    else:
        unread_count = 0
        notifications = [] 
    return render_template('forgot_password.html', email=email, show_reset_form=True, unread_count=unread_count, notifications=notifications)

@app.route('/reset_password', methods=['POST'])
def reset_password():
    email = request.form.get('email')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')

    if new_password != confirm_password:
        flash("Passwords do not match. Please try again.")
        return render_template('forgot_password.html', email=email, show_reset_form=True)

    if not re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$', new_password):
        flash("Password must contain at least 8 characters, including uppercase, lowercase, number, and special character.")
        return render_template('forgot_password.html', email=email, show_reset_form=True)

    user = User.query.filter_by(email=email).first()
    
    if user is not None:
        user.password = bcrypt.generate_password_hash(new_password).decode('utf-8')
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

        send_password_reset_email(user.email)
        create_password_reset_notification(user)

        flash("Password reset successfully! You can now log in with your new password.")
    else:
        flash("User not found.")
        return redirect(url_for('forgot_password'))

    return redirect(url_for('login'))

def send_password_reset_email(email):
    msg = Message(
        subject="Password Reset Confirmation",
        recipients=[email],
        body=(
            "Hello,\n\n"
            "Your password has been successfully reset. You can now log in with your new password.\n\n"
            "If you did not request this change, please contact support immediately.\n\n"
            "Best Regards,\n"
            "The SkillServeX Team"
        )
    )
    mail.send(msg)

def create_password_reset_notification(user):
    if not isinstance(user, User):
        print("Error: 'user' is not a User instance")
        return

    try:
        notification = Notification(
            user_id=user.id,
            sender_id=user.id, 
            notification_type="password_reset",
            msg="Your password was successfully reset."
        )
        db.session.add(notification)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')

    except Exception as e:
        db.session.rollback()
        print(f"Error creating notification: {e}")
   
@app.context_processor
def inject_total_users():
    total_users = User.query.count()
    return dict(total_users=total_users)

@app.before_request
def create_tables():
    if not hasattr(app, 'db_created'):
        db.create_all()
        app.db_created = True

@app.route('/ads.txt')
def serve_ads_txt():
    return send_from_directory(os.getcwd(), 'ads.txt')

@app.route('/robots.txt')
def serve_robots_txt():
    return send_from_directory('static', 'robots.txt', mimetype='text/plain')

@app.route('/sitemap.xml')
def serve_sitemap_xml():
    return send_from_directory('static', 'sitemap.xml', mimetype='application/xml')

@app.teardown_request
def shutdown_session(exception=None):
    if exception:
        db.session.rollback()
    db.session.remove()

if __name__ == '__main__':
    app.run(port=5000)
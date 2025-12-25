from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, Subject, Task, User
from scheduler import generate_schedule
from datetime import datetime, date, timedelta
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-prod' # Needed for session
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///study_planner.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    db.create_all()

# --- Auth Routes ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists')
            return redirect(url_for('register'))
            
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        login_user(user)
        return redirect(url_for('index'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- Main Routes ---

@app.route('/')
@login_required
def index():
    # Check for missed tasks (scheduled before today and not completed)
    today = date.today()
    missed_tasks = Task.query.filter(
        Task.user_id == current_user.id,
        Task.scheduled_date < today,
        Task.is_completed == False
    ).all()
    
    notifications = []
    if missed_tasks:
        notifications.append(f"You have {len(missed_tasks)} missed tasks! Reschedule or mark them done.")

    # Get upcoming exams
    exams = Subject.query.filter(
        Subject.user_id == current_user.id, 
        Subject.exam_date != None
    ).order_by(Subject.exam_date).all()

    return render_template('dashboard.html', notifications=notifications, exams=exams)

@app.route('/setup')
@login_required
def setup():
    return render_template('setup.html')

@app.route('/exams')
@login_required
def exams():
    return render_template('exams.html')

# --- API Endpoints ---

@app.route('/api/subjects', methods=['GET', 'POST'])
@login_required
def handle_subjects():
    if request.method == 'POST':
        data = request.json
        try:
            exam = datetime.strptime(data.get('exam_date'), '%Y-%m-%d').date() if data.get('exam_date') else None
        except:
            exam = None
            
        new_subject = Subject(
            name=data['name'],
            difficulty=int(data['difficulty']),
            total_hours_needed=float(data['total_hours_needed']),
            exam_date=exam,
            color=data.get('color', '#3498db'),
            user_id=current_user.id
        )
        db.session.add(new_subject)
        db.session.commit()
        return jsonify(new_subject.to_dict()), 201
    
    subjects = Subject.query.filter_by(user_id=current_user.id).all()
    return jsonify([s.to_dict() for s in subjects])

@app.route('/api/subjects/<int:sub_id>', methods=['PUT'])
@login_required
def update_subject(sub_id):
    sub = Subject.query.filter_by(id=sub_id, user_id=current_user.id).first_or_404()
    data = request.json
    
    if 'exam_date' in data:
        try:
            sub.exam_date = datetime.strptime(data['exam_date'], '%Y-%m-%d').date() if data['exam_date'] else None
        except:
            pass # Keep old or ignore error
            
    db.session.commit()
    return jsonify(sub.to_dict())

@app.route('/api/subjects/<int:sub_id>', methods=['DELETE'])
@login_required
def delete_subject(sub_id):
    sub = Subject.query.filter_by(id=sub_id, user_id=current_user.id).first_or_404()
    db.session.delete(sub) 
    db.session.commit()
    return jsonify({"message": "Deleted"})

@app.route('/api/subjects/clear', methods=['DELETE'])
@login_required
def clear_subjects():
    try:
        num = Subject.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
        return jsonify({"message": f"Deleted {num} subjects"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/api/tasks', methods=['GET'])
@login_required
def get_tasks():
    tasks = Task.query.filter_by(user_id=current_user.id).order_by(Task.scheduled_date).all()
    return jsonify([t.to_dict() for t in tasks])

@app.route('/api/tasks/<int:task_id>/toggle', methods=['POST'])
@login_required
def toggle_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    task.is_completed = not task.is_completed
    db.session.commit()
    return jsonify(task.to_dict())

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    db.session.delete(task)
    db.session.commit()
    return jsonify({"message": "Deleted"})

@app.route('/api/tasks/all', methods=['DELETE'])
@login_required
def clear_all_tasks():
    Task.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    return '', 204

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    data = request.json
    if 'title' in data: task.title = data['title']
    if 'duration' in data: task.duration_minutes = int(data['duration'])
    db.session.commit()
    return jsonify(task.to_dict())

@app.route('/api/generate-plan', methods=['POST'])
@login_required
def generate_plan():
    today = date.today()
    # Delete future incomplete tasks for THIS user
    Task.query.filter(
        Task.user_id == current_user.id, 
        Task.scheduled_date >= today, 
        Task.is_completed == False
    ).delete()
    
    data = request.json
    daily_hours = float(data.get('daily_hours', 4))
    
    subjects = Subject.query.filter_by(user_id=current_user.id).all()
    
    # Calculate progress (completed minutes per subject)
    completed_tasks = Task.query.filter_by(user_id=current_user.id, is_completed=True).all()
    progress_map = {}
    for t in completed_tasks:
        progress_map[t.subject_id] = progress_map.get(t.subject_id, 0) + t.duration_minutes

    new_tasks_data = generate_schedule(subjects, today, daily_minutes=int(daily_hours*60), progress_map=progress_map)
    
    for t_data in new_tasks_data:
        task = Task(
            subject_id=t_data['subject_id'],
            scheduled_date=t_data['scheduled_date'],
            duration_minutes=t_data['duration_minutes'],
            title=t_data['title'],
            user_id=current_user.id
        )
        db.session.add(task)
    
    db.session.commit()
    return jsonify({"message": "Plan generated", "count": len(new_tasks_data)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)

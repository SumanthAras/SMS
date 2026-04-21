from flask import render_template, redirect, url_for, session, request, flash
from bson.objectid import ObjectId
from database import timetable_collection, faculty_collection
from . import main_bp

@main_bp.route('/')
def index():
    if 'faculty_email' in session:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('main.login'))

@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = faculty_collection.find_one({"email": email})
        
        if user and user.get('password') == password:
            session['faculty_email'] = user['email']
            session['faculty_name'] = user['name']
            session['role'] = user.get('role', 'faculty')
            return redirect(url_for('main.dashboard'))
        else:
            flash("Invalid credentials", "error")
            return redirect(url_for('main.login'))
            
    return render_template("login.html")

@main_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('main.login'))

@main_bp.route('/dashboard')
def dashboard():
    if 'faculty_email' not in session:
        return redirect(url_for('main.login'))
        
    faculty_email = session['faculty_email']
    faculty_name = session['faculty_name']
    
    assigned_data = [
        {"course_name": "Data Structures", "batch": "BCA- A1", "students": 45},
        {"course_name": "Algorithms", "batch": "BCA- B2", "students": 42},
        {"course_name": "Operating Systems", "batch": "MCA", "students": 38}
    ]

    return render_template("dashboard.html", 
                           faculty_name=faculty_name, 
                           email=faculty_email,
                           assigned_data=assigned_data)

@main_bp.route('/timetable')
def timetable_view():
    if 'faculty_email' not in session:
        return redirect(url_for('main.login'))
        
    faculty_email = session['faculty_email']
    faculty_name = session['faculty_name']
    
    if session.get('role') == 'hod':
        timetable_data = list(timetable_collection.find())
        faculties = list(faculty_collection.find({"role": {"$ne": "hod"}}))
    else:
        timetable_data = list(timetable_collection.find({"faculty_email": faculty_email}))
        faculties = []
    
    schedule = {
        "Monday": [c for c in timetable_data if c['day'] == "Monday"],
        "Tuesday": [c for c in timetable_data if c['day'] == "Tuesday"],
        "Wednesday": [c for c in timetable_data if c['day'] == "Wednesday"],
        "Thursday": [c for c in timetable_data if c['day'] == "Thursday"],
        "Friday": [c for c in timetable_data if c['day'] == "Friday"]
    }
    
    return render_template("timetable.html", faculty_name=faculty_name, schedule=schedule, faculties=faculties)

@main_bp.route('/timetable/add', methods=['POST'])
def add_timetable_class():
    if session.get('role') != 'hod':
        return redirect(url_for('main.timetable_view'))
    
    target_email = request.form.get("faculty_email")
    target_faculty = faculty_collection.find_one({"email": target_email})
    target_name = target_faculty['name'] if target_faculty else target_email
    
    new_class = {
        "faculty_email": target_email,
        "faculty_name_assigned": target_name,
        "day": request.form.get("day"),
        "time": request.form.get("time"),
        "course": request.form.get("course"),
        "batch": request.form.get("batch"),
        "room": request.form.get("room")
    }
    timetable_collection.insert_one(new_class)
    return redirect(url_for('main.timetable_view'))

@main_bp.route('/timetable/delete/<class_id>', methods=['POST'])
def delete_timetable_class(class_id):
    if session.get('role') != 'hod':
        return redirect(url_for('main.timetable_view'))
        
    timetable_collection.delete_one({"_id": ObjectId(class_id)})
    return redirect(url_for('main.timetable_view'))

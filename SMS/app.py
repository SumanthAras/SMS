from flask import Flask, render_template, request, jsonify
from pymongo import MongoClient
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from flask_mail import Mail, Message
from flask import Flask, request, jsonify
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv
import os

load_dotenv()


app = Flask(__name__)

# ✅ Secret key for sessions
app.secret_key = os.getenv("FLASK_SECRET_KEY", "your_secret_key")

# ✅ Mail configuration using environment variables
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = 'luminaassitant@gmail.com'
app.config['MAIL_PASSWORD'] = 'itcmytoctxjmkyss'
app.config['MAIL_DEFAULT_SENDER'] = 'luminaassitant@gmail.com'

# ✅ Initialize Flask-Mail
mail = Mail(app)


# Load environment variables
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD")
CLIENT_SECRETS_FILE = "client_secret.json"
SCOPES = ["https://www.googleapis.com/auth/forms.body"]
MONGO_URI = os.getenv("MONGO_URI")  # Make sure to add this to your .env file
# =========================
# CONNECT TO MONGODB
# =========================
client = MongoClient("mongodb://localhost:27017/")
db = client["SMS"]   # your DB name
students_collection = db["students"]


EMAIL_ADDRESS = "luminaassitant@gmail.com"
EMAIL_PASSWORD = "itcmytoctxjmkyss"  # 🔥 NOT normal password
# =========================
# HOME
# =========================

from flask import session

def is_logged_in():
    return 'admin' in session

# LOGIN API
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    username = data.get('username')
    password = data.get('password')

    admin = db["admin"].find_one({
        "username": username,
        "password": password
    })

    if admin:
        session['admin'] = username   # ✅ SESSION CREATED
        return {"status": "success"}
    else:
        return {"status": "fail"}


@app.route('/dashboard_counts')
def dashboard_counts():
    total_students = students_collection.count_documents({})

    pending_docs = students_collection.count_documents({
        "$or": [
            {"documents.sslc": False},
            {"documents.puc": False},
            {"documents.tc": False},
            {"documents.migration": False}
        ]
    })

    from datetime import datetime
    current_year = datetime.now().year

    passed_out = students_collection.count_documents({
        "$expr": {
            "$lte": [
                {"$add": ["$admission_year", "$duration"]},
                current_year
            ]
        }
    })

    return {
        "total": total_students,
        "pending": pending_docs,
        "passed_out": passed_out
    }

@app.route('/')
def home():
    if not is_logged_in():
        return render_template("login.html")  # 🔐 redirect to login

    return render_template("admin_dashboard.html")


@app.route('/enroll', methods=['POST'])
def enroll():

    data = request.get_json()

    email = data.get('email')
    reg_no = data.get('reg_no')
    dob = data.get('dob')

    admission_year = int(data.get('admission_year'))
    duration = int(data.get('duration'))
    doj = data.get('doj')

    passout_year = admission_year + duration

    students_collection.insert_one({
        "reg_no": reg_no,
        "name": data.get('name'),
        "phone": data.get('phone'),
        "email": email,
        "course": data.get('course'),
        "spec": data.get('spec'),
        "batch": data.get('batch'),
        "dob": dob,

        "admission_year": admission_year,
        "duration": duration,
        "doj": doj,
        "passout_year": passout_year,

        "documents": {
            "sslc": False,
            "puc": False,
            "tc": False,
            "migration": False
        },

        "documents_collected": {
            "marksheets": False,
            "pdc": False,
            "tc": False
        }
    })

    # ✅ EMAIL SHOULD BE HERE (same indentation as insert)
    message = f"""
🎓 Admission Confirmation

Dear {data.get('name')},

Your admission is successful ✅

Register Number: {reg_no}
Password (DOB): {dob}

- Admin
"""

    send_email(email, "Admission Confirmation", message)

    return {"message": "Student Enrolled Successfully"}


from datetime import datetime

@app.route('/passed_out_students')
def passed_out_students():

    year_filter = request.args.get('year')  # optional filter

    current_year = datetime.now().year

    students = students_collection.find()
    result = []

    for s in students:
        admission_year = int(s.get("admission_year", 0))
        duration = int(s.get("duration", 0))

        passout_year = admission_year + duration

        # ✅ CHECK PASSED OUT
        if passout_year <= current_year:

            # ✅ APPLY FILTER (if given)
            if year_filter and int(year_filter) != passout_year:
                continue

            result.append({
                "id": str(s['_id']),
                "reg_no": s.get("reg_no"),
                "name": s.get("name"),
                "course": s.get("course"),
                "doj": s.get("doj"),
                "passout_year": passout_year,
                "documents_collected": s.get("documents_collected", {
                    "marksheets": False,
                    "pdc": False,
                    "tc": False
                })
            })

    return jsonify(result)

@app.route('/update_passout_docs', methods=['POST'])
def update_passout_docs():
    data = request.get_json()

    students_collection.update_one(
        {"_id": ObjectId(data['id'])},
        {"$set": {f"documents_collected.{data['doc']}": data['value']}}
    )

    return {"status": "updated"}


from bson.objectid import ObjectId

@app.route('/update_document', methods=['POST'])
def update_document():
    data = request.get_json()

    student_id = data['id']
    doc_name = data['doc']
    value = data['value']

    # ✅ UPDATE DOCUMENT STATUS
    students_collection.update_one(
        {"_id": ObjectId(student_id)},
        {"$set": {f"documents.{doc_name}": value}}
    )

    # ✅ FETCH UPDATED STUDENT
    student = students_collection.find_one({"_id": ObjectId(student_id)})

    docs = student.get('documents', {})

    # ✅ CHECK IF ANY DOC IS MISSING
    if not (docs.get('sslc') and docs.get('puc') and docs.get('tc') and docs.get('migration')):

        message = f"""
📢 Document Submission Pending

Dear {student.get('name')},

Your documents are still pending ❌

Please submit:
- SSLC
- PUC
- TC
- Migration

Submit immediately to avoid issues.

- College Admin
"""

        # ✅ SEND EMAIL
        send_email(
            student.get('email'),
            "Pending Documents",
            message
        )

    return {"status": "updated"}

@app.route('/check_pending_docs')
def check_pending_docs():
    students = students_collection.find()

    for s in students:
        docs = s.get("documents", {})

        # if ANY document is False
        if not all(docs.values()):
            phone = s['phone']
            print(f"📩 DAILY SMS to {phone}: Please submit pending documents")

    return {"status": "checked"}
# =========================
# GET STUDENTS
# =========================
@app.route('/students', methods=['GET'])
def get_students():
    from datetime import datetime
    current_year = datetime.now().year

    students = students_collection.find({
        "$expr": {
            "$gt": [
                {"$add": ["$admission_year", "$duration"]},
                current_year
            ]
        }
    })

    result = []
    for s in students:
        result.append({
            "id": str(s['_id']),
            "name": s['name'],
            "batch": s['batch'],
            "phone": s['phone'],
            "documents": s.get("documents", {})
        })

    return jsonify(result)
def send_email(to_email, subject, message):

    msg = MIMEMultipart()
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = to_email
    msg['Subject'] = subject

    msg.attach(MIMEText(message, 'plain'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()

        print("📧 Email sent to", to_email)

    except Exception as e:
        print("❌ Email Error:", e)

from datetime import datetime

@app.route('/view_students')
def view_students():
    from datetime import datetime
    current_year = datetime.now().year

    students = students_collection.find({
        "$expr": {
            "$gt": [
                {"$add": ["$admission_year", "$duration"]},
                current_year
            ]
        }
    })
    current_year = datetime.now().year

    result = []

    for s in students:
        doj = s.get("doj")

        if doj:
            year = int(doj.split("-")[0])
            current_year = datetime.now().year

            study_year = current_year - year + 1
        else:
            study_year = 0

        result.append({
            "reg_no": s.get("reg_no"),
            "name": s.get("name"),
            "course": s.get("course"),
            "spec": s.get("spec"),
            "batch": s.get("batch"),
            "year": study_year,
            "doj": s.get("doj")
        })

    return jsonify(result)

import time
import threading

def daily_reminder():
    while True:
        students = students_collection.find()

        for student in students:
            docs = student.get('documents', {})

            if not (docs.get('sslc') and docs.get('puc') and docs.get('tc') and docs.get('migration')):

                message = f"""
📢 Reminder: Documents Pending

Dear {student.get('name')},

Your documents are still pending ❌

Please submit immediately.

- College Admin
"""

                send_email(
                    student.get('email'),
                    "Reminder: Pending Documents",
                    message
                )

        time.sleep(86400)  # ⏰ 24 hours

@app.route('/logout')
def logout():
    session.clear()
    return render_template("login.html")

from datetime import datetime

notifications_collection = db["notifications"]

@app.route('/send_notification', methods=['POST'])
def send_notification():
    data = request.get_json()

    audience = data.get('audience')
    message = data.get('message')

    users = []

    if audience == "students":
        users = students_collection.find()
    elif audience == "faculty":
        users = faculty_collection.find()
    else:
        users = list(students_collection.find()) + list(faculty_collection.find())

    emails_sent = []

    for user in users:
        email = user.get("email")

        final_msg = f"""
📢 Notification

From: Srinivas University

{message}

Thanks & Regards  
Admin
"""
        send_email(email, "Important Notification", final_msg)
        emails_sent.append(email)

    # 🔥 SAVE HISTORY
    notifications_collection.insert_one({
        "message": message,
        "audience": audience,
        "total_sent": len(emails_sent),
        "date": datetime.now().strftime("%Y-%m-%d %H:%M")
    })

    return {"status": "Notification Sent"}

@app.route('/notifications')
def get_notifications():
    data = notifications_collection.find().sort("_id", -1)

    result = []
    for n in data:
        result.append({
            "message": n.get("message"),
            "audience": n.get("audience"),
            "date": n.get("date")
        })

    return jsonify(result)

faculty_collection = db["faculty"]

@app.route('/add_faculty', methods=['POST'])
def add_faculty():
    data = request.get_json()

    dob = data.get('dob')

    faculty_collection.insert_one({
        "name": data.get('name'),
        "email": data.get('email'),
        "phone": data.get('phone'),
        "subject": data.get('subject'),
        "dob": dob
    })

    message = f"""
👨‍🏫 Faculty Account Created

Name: {data.get('name')}
Login Email: {data.get('email')}
Password: {dob}

- Admin
"""

    send_email(data.get('email'), "Faculty Login", message)

    return {"status": "Faculty Added"}

@app.route('/dashboard_data')
def dashboard_data():
    total_students = students_collection.count_documents({})
    total_faculty = faculty_collection.count_documents({})

    current_year = datetime.now().year

    passed_out = 0
    pending_docs = 0

    students = students_collection.find()

    for s in students:
        admission_year = int(s.get("admission_year", 0))
        duration = int(s.get("duration", 0))

        if admission_year + duration <= current_year:
            passed_out += 1

        docs = s.get("documents", {})
        if not all(docs.values()):
            pending_docs += 1

    total_notifications = notifications_collection.count_documents({})

    return jsonify({
        "students": total_students,
        "faculty": total_faculty,
        "passed_out": passed_out,
        "pending_docs": pending_docs,
        "notifications": total_notifications
    })

if __name__ == "__main__":
    threading.Thread(target=daily_reminder).start()
    app.run(debug=True, use_reloader=False, port=5001)
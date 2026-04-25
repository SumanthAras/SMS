from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    phone = db.Column(db.String(15))
    course = db.Column(db.String(50))
    dob = db.Column(db.String(20))
    reg_no = db.Column(db.String(20))
    password = db.Column(db.String(20))
    doc_status = db.Column(db.String(20))
    fees_status = db.Column(db.String(20))

class Faculty(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    subject = db.Column(db.String(50))
    phone = db.Column(db.String(15))
    password = db.Column(db.String(20))

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50))
    password = db.Column(db.String(50))
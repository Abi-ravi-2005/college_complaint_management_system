from flask import Flask, render_template, request, redirect, session
from flask_pymongo import PyMongo
from werkzeug.security import generate_password_hash, check_password_hash
from bson.objectid import ObjectId

app = Flask(__name__)
app.secret_key = "secret123"

# MongoDB connection
app.config["MONGO_URI"] = "mongodb://localhost:27017/complaintDB"
mongo = PyMongo(app)

# ---------- Home / Login ----------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        # Admin login check
        if email == "admin@college.com" and password == "admin123":
            session['email'] = email
            session['role'] = 'admin'
            return redirect('/admin_dashboard')
        user = mongo.db.students.find_one({'email': email})
        if user and check_password_hash(user['password'], password):
            session['email'] = email
            session['role'] = 'student'
            return redirect('/student_dashboard')
        return "Invalid credentials"
    return render_template('login.html')

# ---------- Register ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        mongo.db.students.insert_one({'name': name,'email': email,'password': password})
        return redirect('/')
    return render_template('register.html')

# ---------- Logout ----------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ---------- Student Dashboard ----------
@app.route('/student_dashboard')
def student_dashboard():
    if 'email' in session and session.get('role')=='student':
        complaints = list(mongo.db.complaints.find({'email': session['email']}))
        return render_template('student_dashboard.html', complaints=complaints)
    return redirect('/')

# ---------- Add Complaint ----------
@app.route('/add_complaint', methods=['POST'])
def add_complaint():
    if 'email' in session and session.get('role')=='student':
        title = request.form['title']
        category = request.form['category']
        desc = request.form['desc']
        mongo.db.complaints.insert_one({
            'email': session['email'],
            'title': title,
            'category': category,
            'desc': desc,
            'status': 'Pending'
        })
        return redirect('/student_dashboard')
    return redirect('/')

# ---------- Admin Dashboard ----------
@app.route('/admin_dashboard')
def admin_dashboard():
    if 'email' in session and session.get('role')=='admin':
        complaints = list(mongo.db.complaints.find())
        return render_template('admin_dashboard.html', complaints=complaints)
    return redirect('/')

# ---------- Update Complaint Status ----------
@app.route('/update_status/<id>')
def update_status(id):
    if 'email' in session and session.get('role')=='admin':
        complaint = mongo.db.complaints.find_one({'_id': ObjectId(id)})
        if complaint['status'] == 'Pending':
            new_status = 'In-progress'
        elif complaint['status'] == 'In-progress':
            new_status = 'Solved'
        else:
            new_status = 'Solved'
        mongo.db.complaints.update_one({'_id': ObjectId(id)}, {'$set': {'status': new_status}})
        return redirect('/admin_dashboard')
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)

from flask import Flask, render_template, request, redirect, session
from flask_pymongo import PyMongo
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from bson.objectid import ObjectId
import os

app = Flask(__name__)
app.secret_key = "secret123"

# MongoDB connection
app.config["MONGO_URI"] = "mongodb://localhost:27017/complaintDB"
mongo = PyMongo(app)

# Upload folder setup
app.config["UPLOAD_FOLDER"] = "static/uploads"
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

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

# ---------- Add Complaint (with file upload) ----------
@app.route('/add_complaint', methods=['POST'])
def add_complaint():
    if 'email' in session and session.get('role')=='student':
        title = request.form['title']
        category = request.form['category']
        desc = request.form['desc']
        file = request.files.get('file')

        filename = None
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        mongo.db.complaints.insert_one({
            'email': session['email'],
            'title': title,
            'category': category,
            'desc': desc,
            'file': filename,
            'status': 'Pending'
        })
        return redirect('/student_dashboard')
    return redirect('/')

# ---------- Delete Complaint ----------
@app.route('/delete_complaint/<id>')
def delete_complaint(id):
    if 'email' in session and session.get('role')=='student':
        mongo.db.complaints.delete_one({'_id': ObjectId(id), 'email': session['email'], 'status': 'Pending'})
        return redirect('/student_dashboard')
    return redirect('/')

# ---------- Admin Dashboard (with filter) ----------
@app.route('/admin_dashboard')
def admin_dashboard():
    if 'email' in session and session.get('role')=='admin':
        status_filter = request.args.get('status')
        query = {}
        if status_filter:
            query['status'] = status_filter
        complaints = list(mongo.db.complaints.find(query))
        return render_template('admin_dashboard.html', complaints=complaints)
    return redirect('/')

# ---------- Update Complaint Status + Admin Reply ----------
@app.route('/update_status/<id>', methods=['GET', 'POST'])
def update_status(id):
    if 'email' in session and session.get('role') == 'admin':
        complaint = mongo.db.complaints.find_one({'_id': ObjectId(id)})

        if not complaint:
            return redirect('/admin_dashboard')

        # When admin submits reply
        if request.method == 'POST':
            reply = request.form.get('reply', '').strip()
            current_status = complaint.get('status', 'Pending')

            # Toggle status order
            if current_status == 'Pending':
                new_status = 'In-progress'
            elif current_status == 'In-progress':
                new_status = 'Solved'
            else:
                new_status = 'Solved'

            # Update in database
            mongo.db.complaints.update_one(
                {'_id': ObjectId(id)},
                {'$set': {'status': new_status, 'admin_reply': reply}}
            )
            return redirect('/admin_dashboard')

        # Show reply form
        return render_template('reply_form.html', complaint=complaint)

    return redirect('/')


# ---------- Statistics Dashboard ----------
@app.route('/admin_stats')
def admin_stats():
    if 'email' in session and session.get('role')=='admin':
        total = mongo.db.complaints.count_documents({})
        solved = mongo.db.complaints.count_documents({'status': 'Solved'})
        pending = mongo.db.complaints.count_documents({'status': 'Pending'})
        progress = mongo.db.complaints.count_documents({'status': 'In-progress'})
        data = list(mongo.db.complaints.aggregate([{"$group": {"_id": "$category", "count": {"$sum": 1}}}]))
        return render_template('admin_stats.html', total=total, solved=solved, pending=pending, progress=progress, data=data)
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)

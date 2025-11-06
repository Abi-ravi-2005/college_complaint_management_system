# create_admin.py
from pymongo import MongoClient
from werkzeug.security import generate_password_hash
import getpass

# MongoDB connection (change URI if needed)
client = MongoClient("mongodb://127.0.0.1:27017/")
db = client['college_db']            # database name
users = db['users']                  # collection name

name = "Admin"
email = "admin@college.com"

# Ask for plain password securely
plain = getpass.getpass("Enter admin plain password: ")

hashed = generate_password_hash(plain)   # default: pbkdf2:sha256

doc = {
    "name": name,
    "email": email,
    "password": hashed,
    "role": "admin"
}

# Insert (if email exists, replace or skip)
exists = users.find_one({"email": email})
if exists:
    print("Admin already exists. Updating password and role...")
    users.update_one({"email": email}, {"$set": {"password": hashed, "role": "admin", "name": name}})
else:
    users.insert_one(doc)
    print("Admin created.")

print("Stored hashed password:", hashed)

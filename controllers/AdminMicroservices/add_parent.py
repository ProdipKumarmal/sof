import random
import string
import smtplib
from flask import request, jsonify
from email.mime.text import MIMEText
from database.db_handler import get_db_connection
from werkzeug.security import generate_password_hash
from config import EMAIL_HOST, EMAIL_PORT, EMAIL_USER, EMAIL_PASSWORD


def generate_random_password(length=10):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))


def send_email(to_email, parent_name, password):
    message = f"""
Hello {parent_name},

Your parent account has been successfully created.

Your login credentials are given below:

Email: {to_email}
Password: {password}

Please keep your password safe and do not share it with anyone.

Thank you,
SOF Management System
"""

    msg = MIMEText(message)
    msg['Subject'] = "Your Parent Account Login Details"
    msg['From'] = EMAIL_USER
    msg['To'] = to_email

    s = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
    s.starttls()
    s.login(EMAIL_USER, EMAIL_PASSWORD)
    s.sendmail(EMAIL_USER, to_email, msg.as_string())
    s.quit()


def add_parent_controller():
    try:
        data = request.json
        
        parent_name = data["parent_name"]
        email = data["email"]
        phone = data["phone_number"]

        # Generate password
        plain_password = generate_random_password()

        # Hash password
        password_hash = generate_password_hash(plain_password)

        # DB connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Start transaction manually (Disable autocommit)
        conn.autocommit = False

        # Insert using SP (but DO NOT commit yet)
        cursor.callproc("sp_InsertParentUser", [
            parent_name,
            email,
            phone,
            password_hash,
            "parent"
        ])

        # Try sending email BEFORE commit
        try:
            send_email(email, parent_name, plain_password)
        except Exception as email_err:
            conn.rollback()   
            conn.close()

            return jsonify({
                "statuscode": 500,
                "isSuccess": False,
                "message": f"Failed to send email: {str(email_err)}",
                "data": None
            }), 500

        # If everything OK → Commit
        conn.commit()
        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Parent added successfully. Login credentials sent via email.",
            "data": {
                "name": parent_name,
                "email": email,
                "phone_number": phone
            }
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": f"Internal Server Error: {str(e)}",
            "data": None
        }), 500

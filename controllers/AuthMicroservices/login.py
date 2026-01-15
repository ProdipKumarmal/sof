import jwt
import datetime
from flask import request, jsonify
from database.db_handler import get_db_connection
from werkzeug.security import check_password_hash
from config import JWT_SECRET_KEY, JWT_ALGORITHM, JWT_EXPIRY_MINUTES


def login_controller():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch user using stored procedure
    cursor.callproc('sp_LoginUser', [data['email']])
    user = None
    for result in cursor.stored_results():
        user = result.fetchone()

    conn.close()

    # Check email & password
    if user and check_password_hash(user['password_hash'], data['password']):
        
        # ---- JWT Token Generate ----
        payload = {
            "id": user['user_id'],
            "name": user['full_name'],
            "role": user['role'],
            "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=JWT_EXPIRY_MINUTES)
        }

        token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Login Successful",
            "data": {
                "id": user['user_id'],
                "name": user['full_name'],
                "role": user['role'],
                "token": token
            }
        }), 200

    else:
        return jsonify({
            "statuscode": 401,
            "isSuccess": False,
            "message": "Invalid email or password",
            "data": None
        }), 401








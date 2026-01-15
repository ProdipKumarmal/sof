import mysql.connector
from flask import request, jsonify
from database.db_handler import get_db_connection
from werkzeug.security import generate_password_hash

def register_controller():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    hashed_pw = generate_password_hash(data['password'])
    
    try:
        cursor.callproc(
            'sp_RegisterUser',
            [data['fullName'], data['email'], data['phone'], hashed_pw, data['role']]
        )
        conn.commit()
        
        new_id = None
        for result in cursor.stored_results():
            row = result.fetchone()
            if row:
                new_id = row.get('user_id')
        
        conn.close()
        
        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Registration Successful",
            "data": {
                "userId": new_id
            }
        }), 200
        
    except mysql.connector.Error as e:
        print("DB Error:", str(e))
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "Email or Phone already exists or database error",
            "data": None
        }), 400

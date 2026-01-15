import mysql.connector
from database.db_handler import get_db_connection
from flask import request, jsonify



def edit_parent_controller():
    data = request.json

    user_id = data.get("user_id")
    full_name = data.get("full_name")
    email = data.get("email")
    phone_number = data.get("phone_number")
    status = data.get("status")  # "active" or "suspended"

    if not user_id:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "user_id is required",
            "data": None
        }), 400

    # Convert status string to is_active integer
    if status == "active":
        is_active = 1
    elif status == "suspended":
        is_active = 0
    else:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "status must be 'active' or 'suspended'",
            "data": None
        }), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        query = """
            UPDATE users 
            SET full_name = %s,
                email = %s,
                phone_number = %s,
                is_active = %s
            WHERE user_id = %s
        """
        values = (full_name, email, phone_number, is_active, user_id)

        cursor.execute(query, values)
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({
                "statuscode": 404,
                "isSuccess": False,
                "message": "No user found with given user_id",
                "data": None
            }), 404

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "User updated successfully",
            "data": {
                "userId": user_id
            }
        }), 200

    except mysql.connector.Error as e:
        print("DB Error:", str(e))
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "Email already exists or database error",
            "data": None
        }), 400



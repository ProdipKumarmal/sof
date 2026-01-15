import mysql.connector
from flask import request, jsonify
from database.db_handler import get_db_connection



def edit_child_controller():
    data = request.json

    user_id = data.get("user_id")
    full_name = data.get("full_name")
    email = data.get("email")
    class_grade = data.get("class_grade")
    status = data.get("status")  # "active" or "suspended"

    if not user_id:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "user_id is required",
            "data": None
        }), 400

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
        # Update users table
        user_query = """
            UPDATE users 
            SET full_name = %s,
                email = %s,
                is_active = %s
            WHERE user_id = %s
        """
        cursor.execute(user_query, (full_name, email, is_active, user_id))
        user_updated = cursor.rowcount

        #  Update student_profiles table 
        student_query = """
            UPDATE student_profiles
            SET class_grade = %s
            WHERE student_id = %s
        """
        cursor.execute(student_query, (class_grade, user_id))
        

        conn.commit()

        if user_updated == 0:
            return jsonify({
                "statuscode": 404,
                "isSuccess": False,
                "message": "No user found with given user_id",
                "data": None
            }), 404

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "User and student profile updated successfully",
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






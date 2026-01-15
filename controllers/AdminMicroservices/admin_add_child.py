from flask import request, jsonify
from database.db_handler import get_db_connection
from werkzeug.security import generate_password_hash


def admin_add_child_controller():
    try:
        data = request.json

        parent_id = data["parent_id"]
        full_name = data["full_name"]
        email = data["email"]
        password = data["password"]    
        class_grade = data["class_grade"]
        school_name = data["school_name"]

        # Hash the password
        password_hash = generate_password_hash(password)

        conn = get_db_connection()
        cursor = conn.cursor()

        conn.autocommit = False  # Start transaction manually

        # Insert student into users table
        insert_user = """
            INSERT INTO users (full_name, email, password_hash, role, is_active)
            VALUES (%s, %s, %s, 'student', 1)
        """
        cursor.execute(insert_user, (full_name, email, password_hash))
        student_id = cursor.lastrowid

        # Insert into student_profiles table
        insert_profile = """
            INSERT INTO student_profiles (student_id, parent_id, class_grade, school_name)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(insert_profile, (student_id, parent_id, class_grade, school_name))

        conn.commit()
        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Student added successfully.",
            "data": {
                "student_id": student_id,
                "parent_id": parent_id,
                "full_name": full_name,
                "email": email,
                "class_grade": class_grade,
                "school_name": school_name
            }
        }), 200

    except Exception as e:
        try:
            conn.rollback()
            conn.close()
        except:
            pass

        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": f"Internal Server Error: {str(e)}",
            "data": None
        }), 500

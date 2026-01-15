from flask import request, jsonify
from database.db_handler import get_db_connection


def get_parents_controller():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT user_id, full_name 
            FROM users 
            WHERE role='parent' AND is_active=1
        """)

        parents = cursor.fetchall()

        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Parent list fetched successfully.",
            "data": parents
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": f"Internal Server Error: {str(e)}",
            "data": None
        }), 500

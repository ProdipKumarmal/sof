from flask import jsonify
from database.db_handler import get_db_connection

def subjects_controller():
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute("SELECT * FROM subjects")
        res = cur.fetchall()

        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Subjects fetched successfully",
            "data": res
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to fetch subjects",
            "data": str(e)   
        }), 500

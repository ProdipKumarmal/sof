from flask import request, jsonify
from database.db_handler import get_db_connection


def save_answer_controller():
    data = request.json
    
    attempt_id = data.get('attemptId')
    question_id = data.get('questionId')
    selected_option = data.get('selectedOption')
    time_spent = data.get('timeSpent', 0)

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Call Stored Procedure
        cursor.callproc('sp_SaveAnswer', [
            attempt_id,
            question_id,
            selected_option,
            time_spent
        ])

        # --- Fetch SP output (VERY IMPORTANT) ---
        result_data = []
        for result in cursor.stored_results():
            result_data = result.fetchall()

        conn.commit()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Answer saved successfully",
            "data": result_data  
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to save answer",
            "data": str(e)
        }), 500

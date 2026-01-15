from flask import request, jsonify
from database.db_handler import get_db_connection


def submit_test_controller():
    data = request.json
    attempt_id = data.get('attemptId')

    if not attempt_id:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "attemptId is required"
        }), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.callproc("sp_submit_score_test", [attempt_id])

        # Stored Procedure Output
        sp_output = None
        for result in cursor.stored_results():
            sp_output = result.fetchone()

        conn.commit()
        conn.close()

        # Debug
        print("DB RETURNED:", sp_output)

        if not sp_output:
            return jsonify({
                "statuscode": 500,
                "isSuccess": False,
                "message": "Stored procedure returned no data",
                "data": None
            }), 500

        # --- SAFE ACCESS (prevents KeyError) ---
        questions_answered = sp_output.get("questions_answered", 0)
        correct_answers = sp_output.get("correct_answers", 0)
        score_obtained = float(sp_output.get("score_obtained", 0))
        total_questions = sp_output.get("total_questions", 30)
        student_name = sp_output.get("student_name", "Unknown") 
        student_id = sp_output.get("student_id", 0)
    


        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Test Submitted Successfully",
            "data": {
                "attemptId": attempt_id,
                "studentId": student_id,     
                "studentName": student_name,
                "totalAnswered": questions_answered,
                "correctAnswers": correct_answers,
                "score": score_obtained,
                "totalQuestions": total_questions
            }
        }), 200

    except Exception as e:
        print(f"ERROR: {e}")
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to submit test",
            "data": str(e)
        }), 500

from flask import jsonify, request
from database.db_handler import get_db_connection

def fetch_tests_controller():
    student_id = request.json.get('student_id')

    if not student_id:
        return jsonify({"statuscode": 400, "isSuccess": False, "message": "student_id is required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.callproc('sp_GetTestsByStudent', [student_id])
        
        rows = []
        for result in cursor.stored_results():
            rows = result.fetchall()

        cursor.close()
        conn.close()

        # --- DATA ENRICHMENT LOOP ---
        for row in rows:
            # 1. Ensure basic keys exist (defaults to 0 if null)
            row['correct_answers'] = row.get('correct_answers') or 0
            row['incorrect_answers'] = row.get('incorrect_answers') or 0
            row['accuracy_percentage'] = float(row.get('accuracy_percentage') or 0)

            # 2. Add the Nested Object ONLY if test is completed
            if row.get('status') == 'completed':
                
                # Logic for Time Management Label
                time_taken = row.get('time_taken_seconds') or 0
                duration_sec = (row.get('duration_minutes') or 0) * 60
                
                time_status = "Good"
                if duration_sec > 0:
                    if time_taken > (duration_sec * 0.9): time_status = "Needs Improvement"
                    elif time_taken < (duration_sec * 0.2): time_status = "Rushed"

                # Inject the nested object
                row['performance_breakdown'] = {
                    "accuracy": row['accuracy_percentage'],
                    "timeManagement": time_status
                }
            else:
                # If pending, keep breakdown null or empty
                row['performance_breakdown'] = None

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Tests fetched successfully",
            "data": rows  # Returns original structure + new keys
        }), 200

    except Exception as e:
        return jsonify({"statuscode": 500, "isSuccess": False, "message": str(e)}), 500
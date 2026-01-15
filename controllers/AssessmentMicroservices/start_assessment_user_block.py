from flask import request, jsonify
from database.db_handler import get_db_connection

def start_test_controller():
    data = request.json
    student_id = data.get('studentId')
    test_id = data.get('testId')

    # --- VALIDATION ---
    if not student_id or not test_id:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "studentId and testId are required",
            "data": None
        }), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # 1. Check if attempt exists
        cursor.execute("""
            SELECT attempt_id, completed_at 
            FROM test_attempts 
            WHERE test_id = %s AND student_id = %s
        """, (test_id, student_id))
        
        existing_attempt = cursor.fetchone()

        # --- SCENARIO 1: TEST ALREADY SUBMITTED ---
        if existing_attempt and existing_attempt['completed_at']:
            conn.close()
            return jsonify({
                "statuscode": 403,
                "isSuccess": False,
                "message": "You have already attempted this test.",
                "data": {
                    "attempt_id": existing_attempt['attempt_id'],
                    "completed": True
                }
            }), 403

        # --- SCENARIO 2: RESUME TEST ---
        if existing_attempt and not existing_attempt['completed_at']:

            cursor.execute("SELECT * FROM tests WHERE test_id = %s", (test_id,))
            test = cursor.fetchone()

            cursor.execute("""
                SELECT 
                    q.question_id,
                    q.question_text,
                    q.option_a,
                    q.option_b,
                    q.option_c,
                    q.option_d,
                    q.has_image,
                    q.diagram_url 
                FROM test_questions_map tqm
                JOIN questions q ON tqm.question_id = q.question_id
                WHERE tqm.test_id = %s
            """, (test_id,))

            questions = cursor.fetchall()

            conn.close()

            return jsonify({
                "statuscode": 200,
                "isSuccess": True,
                "message": "Resuming Test...",
                "data": {
                    "test": test,
                    "attempt_id": existing_attempt['attempt_id'],
                    "questions": questions,
                    "is_resume": True
                }
            }), 200

        # --- SCENARIO 3: START NEW TEST ---
        cursor.execute("SELECT * FROM tests WHERE test_id = %s", (test_id,))
        test = cursor.fetchone()

        cursor.execute("""
            INSERT INTO test_attempts (test_id, student_id, start_time) 
            VALUES (%s, %s, NOW())
        """, (test_id, student_id))
        
        new_attempt_id = cursor.lastrowid

        cursor.execute("""
            SELECT 
                q.question_id,
                q.question_text,
                q.option_a,
                q.option_b,
                q.option_c,
                q.option_d,
                q.has_image,
                q.diagram_url
            FROM test_questions_map tqm
            JOIN questions q ON tqm.question_id = q.question_id
            WHERE tqm.test_id = %s
        """, (test_id,))

        questions = cursor.fetchall()

        conn.commit()
        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "New Test Started",
            "data": {
                "test": test,
                "attempt_id": new_attempt_id,
                "questions": questions,
                "is_resume": False
            }
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to start test",
            "data": str(e)
        }), 500

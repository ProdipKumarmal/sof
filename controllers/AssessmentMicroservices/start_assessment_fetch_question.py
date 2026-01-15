from flask import request, jsonify
from database.db_handler import get_db_connection



def start_dynamic_assessment_controller():
    data = request.json
    
    # Inputs from Frontend
    student_id = data.get('studentId')
    subject_id = data.get('subjectId')
    difficulty = data.get('difficulty')
    class_grade = data.get('classGrade')
    num_questions = data.get('numQuestions', 10)

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Call Stored Procedure
        cursor.callproc('sp_StartDynamicTest', [
            student_id, 
            subject_id, 
            difficulty, 
            class_grade, 
            num_questions
        ])
        conn.commit()
        
        # Fetch results
        results = []
        for res in cursor.stored_results():
            results = res.fetchall()
        
        if not results:
            return jsonify({
                "statuscode": 404,
                "isSuccess": False,
                "message": "No questions found for this criteria",
                "data": None
            }), 404

        formatted_response = {
            "testId": results[0]['test_id'],
            "attemptId": results[0]['attempt_id'],
            "questions": results
        }

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Dynamic Assessment Successfully",
            "data": formatted_response
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to start assessment",
            "data": str(e)
        }), 500

    finally:
        try:
            conn.close()
        except:
            pass

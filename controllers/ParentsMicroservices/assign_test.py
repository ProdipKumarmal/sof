import datetime
from flask import request, jsonify
from database.db_handler import get_db_connection

def assign_test_controller():
    data = request.json
    
    # Inputs
    student_id = data.get('studentId')
    creator_id = data.get('creatorId')
    subject_id = data.get('subjectId')
    questions = data.get('questions')
    time_limit = data.get('timeLimit')
    difficulty = data.get('difficulty')
    
    # Default due date = now + 7 days
    due_date = data.get(
        'dueDate', 
        (datetime.date.today() + datetime.timedelta(days=7)).isoformat()
    )

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.callproc('sp_AssignTest', [
            student_id,
            creator_id,
            subject_id,
            questions,
            time_limit,
            difficulty,
            due_date
        ])
        
        conn.commit()
        
        # Fetch stored procedure result
        result = None
        for res in cursor.stored_results():
            result = res.fetchone()
            
        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Test assigned successfully",
            "data": result
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to assign test",
            "data": str(e)
        }), 500

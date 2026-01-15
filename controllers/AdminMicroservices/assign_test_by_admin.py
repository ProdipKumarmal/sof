from flask import request, jsonify
from database.db_handler import get_db_connection

# ---------------------------------------------------------
# 1. FETCH STUDENTS FOR SELECTION LIST (GET)
# ---------------------------------------------------------
def get_students_name_controller():
    grade_filter = request.args.get('grade') 
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        sql = """
            SELECT 
                u.user_id, 
                u.full_name, 
                u.email, 
                sp.class_grade,
                p.full_name AS parent_name
            FROM users u
            JOIN student_profiles sp ON u.user_id = sp.student_id
            LEFT JOIN users p ON sp.parent_id = p.user_id
            WHERE u.role = 'student' AND u.is_active = 'active'
        """
        
        params = []
        if grade_filter and grade_filter != 'All Grades':
            sql += " AND sp.class_grade = %s"
            params.append(grade_filter)
            
        cursor.execute(sql, params)
        students = cursor.fetchall()
        conn.close()
        
        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "data": students
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": str(e)
        }), 500


# ---------------------------------------------------------
# 2. BULK ASSIGN TEST (POST)
# ---------------------------------------------------------
def get_admin_users_controller():
    data = request.json
    
    # Inputs from the Admin Modal
    test_name = data.get('testName')
    subject_id = data.get('subjectId') 
    grade_level = data.get('gradeLevel') 
    duration = data.get('duration')
    total_questions = data.get('totalQuestions')
    due_date = data.get('dueDate')
    student_ids = data.get('studentIds') 
    creator_id = data.get('adminId') 

    if not student_ids or not test_name:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "Missing required fields"
        }), 400

    assigned_count = 0
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Loop through every selected student and create a test for them
        for s_id in student_ids:
            cursor.callproc('sp_AssignTest_Admin', [
                s_id,
                creator_id,
                subject_id,
                total_questions,
                duration,
                'medium', 
                due_date,
                test_name 
            ])
            # Consume result to prevent "Commands out of sync" error in loop
            for _ in cursor.stored_results(): pass
            
            assigned_count += 1

        conn.commit()
        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": f"Test successfully assigned to {assigned_count} students."
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to assign tests",
            "data": str(e)
        }), 500


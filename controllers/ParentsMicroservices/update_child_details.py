from flask import request, jsonify
from database.db_handler import get_db_connection

def update_child_details_controller():
    data = request.get_json()
    required = ['student_id', 'class_grade', 'school_name', 'avatar_url']
    if not data or any(f not in data for f in required):
        return jsonify({'error': 'student_id, class_grade, school_name and avatar_url are required in payload'}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.callproc(
            'sp_UpdateChildDetails',
            [
                data['student_id'],
                data['class_grade'],
                data['school_name'],
                data['avatar_url'],
            ],
        )
        conn.commit()
        return jsonify({'message': 'Child details updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn:
            conn.close()
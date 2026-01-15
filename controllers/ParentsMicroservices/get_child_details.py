from flask import jsonify, request
from database.db_handler import get_db_connection

def get_child_details_controller():
    data = request.get_json()
    if not data or 'parent_id' not in data:
        return jsonify({'error': 'parent_id is required in payload'}), 400

    parent_id = data['parent_id']
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.callproc('sp_GetChildDetails', [parent_id])
        students = []
        for res in cursor.stored_results():
            rows = res.fetchall()
            columns = [col[0] for col in res.description]
            for row in rows:
                students.append(dict(zip(columns, row)))
        return jsonify(students)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn:
            conn.close()
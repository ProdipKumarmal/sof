from flask import request, jsonify
from database.db_handler import get_db_connection


def get_study_metadata_controller():
    conn = None
    cursor = None
    try:
        req_data = request.get_json(force=True, silent=True) or {}
        subject_id = req_data.get('subject_id')


        conn = get_db_connection()
        # Use dictionary=True to get JSON-ready results (e.g. {'id': 1, 'name': 'Math'})
        cursor = conn.cursor(dictionary=True)


        # --- SCENARIO 1: No Subject ID provided -> Return All Subjects ---
        if not subject_id:
            query = "SELECT subject_id, subject_name FROM subjects"
            cursor.execute(query)
            result_data = cursor.fetchall()
            message = "All subjects fetched successfully"
            data_key = "subjects"


        # --- SCENARIO 2: Subject ID provided -> Return Topics for that Subject ---
        else:
            query = """
                SELECT topic_id, subject_id, topic_name
                FROM topics
                WHERE subject_id = %s
            """
            cursor.execute(query, (subject_id,))
            result_data = cursor.fetchall()
            message = f"Topics fetched for subject_id {subject_id}"
            data_key = "topics"


        # Return the Success Response
        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": message,
            "data": {
                data_key: result_data
            }
        }), 200


    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "An error occurred",
            "data": str(e)
        }), 500
       
    

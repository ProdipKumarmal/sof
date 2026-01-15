from flask import request, jsonify
from database.db_handler import get_db_connection

def generate_controller():
    try:
        d = request.json
        conn = get_db_connection()
        cur = conn.cursor()

        cur.callproc(
            'sp_GenerateTest',
            [
                d['studentId'],
                d['studentId'],
                d['subjectId'],
                d['questions'],
                d['timeLimit'],
                d['difficulty'],
                '2025-12-01 00:00:00'
            ]
        )

        test_id = None

        # Loop through all result sets
        for result in cur.stored_results():
            row = result.fetchone()
            if row:
                test_id = row[0]   # SELECT new_test_id returns only 1 column

        if not test_id:
            raise Exception("Stored procedure did not return test_id")

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Test Created Successfully",
            "data": {"testId": test_id}
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to create test",
            "data": str(e)
        }), 500

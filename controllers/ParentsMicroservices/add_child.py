import mysql.connector
from flask import request, jsonify
from database.db_handler import get_db_connection
from werkzeug.security import generate_password_hash


def add_child_controller():
    data = request.json
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    hashed_pw = generate_password_hash(data['childPassword'])

    try:
        # Call Stored Procedure
        cursor.callproc('sp_AddChild', [
            data['parentId'],
            data['childName'],
            data['childEmail'],
            hashed_pw,
            data['grade'],
            data['school']
        ])

        # ============================
        # Fetch SP result (VERY IMPORTANT)
        # ============================
        result_data = []
        for result in cursor.stored_results():
            result_data = result.fetchall()  

        conn.commit()
        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Child added successfully!",
            "data": result_data  
        }), 200

    except mysql.connector.Error as err:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "Failed to add child",
            "data": str(err)
        }), 400

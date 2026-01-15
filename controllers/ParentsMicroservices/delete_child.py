import mysql.connector
from flask import request, jsonify
from database.db_handler import get_db_connection


def delete_child_controller():
    data = request.json
    parent_id = data.get('parent_id')
    student_id = data.get('student_id')


    if not parent_id or not student_id:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "parent_id and student_id are required"
        }), 400


    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)


        # Call the Cleanup Procedure
        cursor.callproc('sp_DeleteChild', [parent_id, student_id])
        conn.commit()
        
        cursor.close()
        conn.close()


        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Child account deleted successfully"
        }), 200


    except mysql.connector.Error as err:
        return jsonify({
            "statuscode": 400, 
            "isSuccess": False, 
            "message": str(err) 
        }), 400


    except Exception as e:
        return jsonify({
            "statuscode": 500, 
            "isSuccess": False, 
            "message": "Server Error",
            "data": str(e)
        }), 500

from flask import jsonify
from database.db_handler import get_db_connection

def get_self_practice_stats_controller(student_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Call SP
        cursor.callproc('sp_GetSelfPracticeDashboard', [student_id])
        
        # MySQL returns an iterator for multiple result sets
        stored_results = cursor.stored_results()
        
        # 1. Fetch Stats (First Result Set)
        stats_data = next(stored_results).fetchone()
        
        # 2. Fetch Recommendations (Second Result Set)
        recs_data = next(stored_results).fetchall()
        
        conn.close()

        # Format Response
        response = {
            "stats": {
                "sessionsThisWeek": stats_data['sessions_this_week'],
                "questionsSolved": stats_data['questions_solved'],
                "averageAccuracy": stats_data['avg_accuracy']
            },
            "recommended": []
        }

        # Process Recommendations
        for row in recs_data:
            rec_obj = {
                "topic": row['topic_name'],
                "tag": row['tag'], 
                "detail": ""
            }
            
            # Logic for detail text only 
            if row['tag'] == 'Priority':
                rec_obj['detail'] = f"{int(row['accuracy'])}% accuracy - needs practice"
            else:
                days = row['days_since_last_practice']
                rec_obj['detail'] = f"Last practiced {days} days ago"
            
            response["recommended"].append(rec_obj)

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Dashboard data fetched",
            "data": response
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": str(e),
            "data": None
        }), 500

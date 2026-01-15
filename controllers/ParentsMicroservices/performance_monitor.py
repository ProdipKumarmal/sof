from flask import jsonify
from database.db_handler import get_db_connection

def get_dashboard_analytics_controller(student_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Call the Master Stored Procedure
        cursor.callproc('test_sp_GetParentDashboardAnalytics', [student_id])
        
        # MySQL returns multiple result sets. We fetch them one by one.
        stored_results = cursor.stored_results()
        
        # --- 1. KPI Data ---
        # Use next() to get the iterator, then fetchone() for the single row
        kpi_result = next(stored_results)
        kpi_data = kpi_result.fetchone() if kpi_result else None
        
        # --- 2. Line Chart (Progress) ---
        line_result = next(stored_results)
        line_data = line_result.fetchall() if line_result else []
        
        # --- 3. Bar Chart (Subjects) ---
        bar_result = next(stored_results)
        bar_data = bar_result.fetchall() if bar_result else []
        
        # --- 4. Topic Analysis (Radar + Weak/Strong) ---
        topic_result = next(stored_results)
        topic_data = topic_result.fetchall() if topic_result else []

        # --- 5. Rank Result ---
        rank_result = next(stored_results)
        rank_data = rank_result.fetchone() if rank_result else None
        
        conn.close()

        # --- Data Processing ---
        
        # Separate Topics into Weak (< 60%) and Strong (>= 80%)
        weak_areas = [t for t in topic_data if t['accuracy'] < 60][:3] 
        strong_areas = [t for t in topic_data if t['accuracy'] >= 80][:3] 
        
        # Radar Chart data (limit to top 6 for visual clarity)
        radar_data = topic_data[:6] 

        # Rank Logic 
        rank = rank_data['student_rank'] if rank_data else None 

        # Construct Response
        response_data = {
            "kpi": {
                "totalTests": kpi_data['total_tests'] if kpi_data else 0,
                "averageScore": kpi_data['average_score'] if kpi_data else 0,
                "improvement": kpi_data['improvement_percentage'] or 0 if kpi_data else 0,
                "rank": rank
            },
            "charts": {
                "progressLine": {
                    "labels": [x['label'] for x in line_data],
                    "data": [x['value'] for x in line_data]
                },
                "subjectBar": {
                    "labels": [x['label'] for x in bar_data],
                    "data": [x['value'] for x in bar_data]
                },
                "topicRadar": {
                    "labels": [x['topic_name'] for x in radar_data],
                    "data": [x['accuracy'] for x in radar_data]
                }
            },
            "insights": {
                "weakAreas": weak_areas,
                "strongAreas": strong_areas
            }
        }

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Dashboard analytics fetched successfully",
            "data": response_data
        }), 200

    except Exception as e:
        print(f"Dashboard Error: {e}")
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to fetch dashboard analytics",
            "data": str(e)
        }), 500

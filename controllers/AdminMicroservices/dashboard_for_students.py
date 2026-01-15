from flask import jsonify
from database.db_handler import get_db_connection

def admin_dashboard_controller():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # ==================================================
        # 1. FETCH KPI CARDS
        # ==================================================
        
        # A. Student Counts
        cursor.execute("""
            SELECT 
                COUNT(*) as total_students,
                SUM(CASE WHEN is_active = 'active' THEN 1 ELSE 0 END) as active_students
            FROM users 
            WHERE role = 'student'
        """)
        student_stats = cursor.fetchone()

        # B. Platform Usage Stats (Tests & Scores)
        cursor.execute("""
            SELECT 
                COUNT(*) as total_tests_completed,
                IFNULL(AVG(score_obtained), 0) as avg_platform_score
            FROM test_attempts 
            WHERE completed_at IS NOT NULL
        """)
        test_stats = cursor.fetchone()

        # ==================================================
        # 2. FETCH STUDENT MANAGEMENT TABLE
        # ==================================================
        # This joins Users (Student), Profiles, Users (Parent), and Aggregates Test Attempts
        query = """
            SELECT 
                u.user_id,
                u.full_name AS student_name,
                u.email AS student_email,
                u.is_active AS account_status, -- Assumes you added a 'is_active' col to users
                sp.class_grade,
                
                -- Parent Details
                parent.full_name AS parent_name,
                parent.email AS parent_email,
                
                -- Performance Aggregates
                COUNT(ta.attempt_id) AS tests_completed,
                IFNULL(ROUND(AVG(ta.score_obtained), 0), 0) AS avg_score
            
            FROM users u
            JOIN student_profiles sp ON u.user_id = sp.student_id
            LEFT JOIN users parent ON sp.parent_id = parent.user_id
            LEFT JOIN test_attempts ta ON u.user_id = ta.student_id AND ta.completed_at IS NOT NULL
            
            WHERE u.role = 'student'
            GROUP BY u.user_id
            ORDER BY u.created_at DESC
        """
        
        cursor.execute(query)
        students_list = cursor.fetchall()

        conn.close()

        # ==================================================
        # 3. CONSTRUCT RESPONSE
        # ==================================================
        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Admin Dashboard Data Fetched",
            "data": {
                "kpi": {
                    "totalStudents": student_stats['total_students'],
                    "active": student_stats['active_students'] or student_stats['total_students'],
                    "totalTestsCompleted": test_stats['total_tests_completed'],
                    "avgPlatformScore": round(test_stats['avg_platform_score'], 1)
                },
                "students": students_list
            }
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to fetch admin dashboard",
            "data": str(e)
        }), 500
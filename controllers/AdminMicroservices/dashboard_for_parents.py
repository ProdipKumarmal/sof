from flask import jsonify
from database.db_handler import get_db_connection

def parents_management_controller():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # ==================================================
        # 1. FETCH KPI CARDS
        # ==================================================
        # 1. FETCH KPI CARDS
        cursor.execute("""
            SELECT 
                COUNT(*) as total_parents,

                -- Active users: is_active = 1
                SUM(
                    CASE 
                        WHEN is_active = 1 THEN 1 
                        ELSE 0 
                    END
                ) AS active_parents,

                -- Suspended users: is_active = 0 OR is_active IS NULL
                SUM(
                    CASE 
                        WHEN is_active = 0 OR is_active IS NULL THEN 1
                        ELSE 0 
                    END
                ) AS suspended_parents,

                SUM(CASE WHEN subscription_plan = 'premium' THEN 1 ELSE 0 END) AS premium_users

            FROM users 
            WHERE role = 'parent'
        """)
        stats = cursor.fetchone()

        # ==================================================
        # 2. FETCH PARENTS LIST (With Children Count)
        # ==================================================
        # We JOIN with student_profiles to count how many kids each parent has
        query = """
            SELECT 
                u.user_id,
                u.full_name AS parent_name,
                u.email AS parent_email,
                IFNULL(u.phone_number, 'N/A') AS contact,
                COALESCE(u.is_active, 0) AS is_active,
                u.subscription_plan,
                DATE_FORMAT(u.created_at, '%m/%d/%Y') AS registered_date,
                
                -- Count Children linked to this parent
                COUNT(sp.student_id) AS children_count
            
            FROM users u
            LEFT JOIN student_profiles sp ON u.user_id = sp.parent_id
            
            WHERE u.role = 'parent'
            GROUP BY u.user_id
            ORDER BY u.created_at DESC
        """
        
        cursor.execute(query)
        parents_list = cursor.fetchall()

        conn.close()

        # ==================================================
        # 3. CONSTRUCT RESPONSE
        # ==================================================
        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Parents data fetched successfully",
            "data": {
                "kpi": {
                    "totalParents": stats['total_parents'],
                    "active": stats['active_parents'] or 0,
                    "suspended": stats['suspended_parents'] or 0,
                    "premiumUsers": stats['premium_users'] or 0
                },
                "parents": parents_list
            }
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to fetch parents data",
            "data": str(e)
        }), 500
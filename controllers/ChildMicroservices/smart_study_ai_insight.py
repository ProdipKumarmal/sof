import json
from flask import jsonify
from mistralai import Mistral
import google.generativeai as genai
from database.db_handler import get_db_connection
from config import GEMINI_API_KEY, MISTRAL_API_KEY, ACTIVE_AI_PROVIDER, MODEL, MISTRAL_MODEL

# --- HELPER: GENERATE TIPS ---
def generate_tips_with_ai(weak_topics):
    if not weak_topics: return []

    topics_str = ", ".join([f"{t['topic_name']} ({t['accuracy']}%)" for t in weak_topics])
    
    system_prompt = f"""
    You are an expert academic tutor. 
    A student is struggling with: {topics_str}.
    TASK: Provide 3 short, bulleted study tips for EACH topic.
    OUTPUT: JSON Array: [{{ "topic": "...", "tips": ["...", "...", "..."] }}]
    """

    try:
        if ACTIVE_AI_PROVIDER == 'gemini':
            genai.configure(api_key=GEMINI_API_KEY)
            model = genai.GenerativeModel(MODEL)
            response = model.generate_content(system_prompt)
            text_resp = response.text
        elif ACTIVE_AI_PROVIDER == 'mistral':
    
            client = Mistral(api_key=MISTRAL_API_KEY)

            response = client.chat.complete(
                model=MISTRAL_MODEL,
                messages=[{"role": "user", "content": system_prompt}]
            )

            text_resp = response.choices[0].message["content"]

        
        clean_json = text_resp.replace("```json", "").replace("```", "").strip()
        return json.loads(clean_json)
    except Exception as e:
        print(f"AI Tips Error: {e}")
        return []

# --- HELPER: GENERATE RECOMMENDATION CARD ---
def generate_daily_recommendation(weakest_topic):
    if not weakest_topic:
        return "Great job! You have no weak areas today. Keep practicing."

    topic = weakest_topic['topic_name']
    curr = weakest_topic['accuracy']
    target = int(curr) + 15

    system_prompt = f"""
    Student Weakest Topic: {topic} (Accuracy: {curr}%).
    TASK: Write a recommendation strictly in this format:
    "Focus on **{topic}** for 30 minutes. Complete 15 practice questions to improve your accuracy from {curr}% to {target}%."
    "Based on your learning pattern, the best time to study this topic is in the [Morning/Evening]."
    Output ONLY the text.
    """

    try:
        if ACTIVE_AI_PROVIDER == 'gemini':
            genai.configure(api_key=GEMINI_API_KEY)
            model = genai.GenerativeModel(MODEL)
            return model.generate_content(system_prompt).text.strip()
        elif ACTIVE_AI_PROVIDER == 'mistral':
            client = Mistral(api_key=MISTRAL_API_KEY)

            response = client.chat.complete(
                model=MISTRAL_MODEL,
                messages=[{"role": "user", "content": system_prompt}]
            )

            return response.choices[0].message["content"].strip()

    except Exception as e:
        return f"Focus on {topic} today to improve your score."

# --- MAIN CONTROLLER FUNCTION ---
def smart_study_controller(student_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # 1. Get Data via Stored Procedure
        cursor.callproc('sp_GetTopicPerformance', [student_id])
        
        topic_data = []
        for result in cursor.stored_results():
            topic_data = result.fetchall()
            
        conn.close()

        # 2. Process Data
        weak_areas = [t for t in topic_data if t['status'] == 'Weak']
        strong_areas = [t for t in topic_data if t['status'] == 'Strong']

        # 3. AI Content Generation
        ai_tips = []
        daily_rec = "Keep up the good work!"

        if weak_areas:
            # Generate Tips
            ai_tips = generate_tips_with_ai(weak_areas)
            
            # Generate Daily Recommendation (Based on lowest score)
            weakest = sorted(weak_areas, key=lambda x: x['accuracy'])[0]
            daily_rec = generate_daily_recommendation(weakest)

        # 4. Summary Metrics
        summary = {
            "weakCount": len(weak_areas),
            "strongCount": len(strong_areas),
            "overallProgress": round(sum(t['accuracy'] for t in topic_data) / len(topic_data)) if topic_data else 0
        }

        # 5. Final Response
        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Smart Study Insights Generated",
            "data": {
                "summary": summary,
                "todaysRecommendation": daily_rec,
                "weakAreas": weak_areas,
                "tipsForImprovement": ai_tips,
                "strongAreas": strong_areas
            }
        }), 200

    except Exception as e:
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": "Failed to generate insights",
            "data": str(e)
        }), 500
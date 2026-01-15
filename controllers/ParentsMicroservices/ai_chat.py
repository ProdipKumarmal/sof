import os
import re
import time
import json
import uuid
from fpdf import FPDF
from mistralai import Mistral
from datetime import datetime
from flask import request, jsonify
import google.generativeai as genai
from database.db_handler import get_db_connection
from config import GEMINI_API_KEY, BASE_URL, MISTRAL_API_KEY, ACTIVE_AI_PROVIDER

# Configure AI
genai.configure(api_key=GEMINI_API_KEY)
os.makedirs("static/study_materials", exist_ok=True)

# ====================================================
#  2. DYNAMIC AI PROMPT ENGINE
# ====================================================
def generate_dynamic_response(student_name, grade, weak_topics, strong_topics, user_msg):
    weak_str = ", ".join([t['topic_name'] for t in weak_topics]) if weak_topics else "None"
    strong_str = ", ".join([t['topic_name'] for t in strong_topics]) if strong_topics else "None"

    system_prompt = f"""
    You are "EduBot", an intelligent academic mentor for parents.
    === STUDENT PROFILE ===
    Name: {student_name}
    Grade: {grade}
    Strong Areas: {strong_str}
    Weak Areas: {weak_str}
    === USER MESSAGE ===
    "{user_msg}"
    === YOUR GOAL ===
    1. Analyze the user's message.
    2. If they ask about performance, summarize the Weak/Strong areas naturally.
    3. CRITICAL: If there are Weak Areas, verbally suggest specific actions in your text.
       - Example: "Since {student_name} is struggling with {weak_str}, would you like me to **create a question bank** or **assign a practice test** for it?"
    4. Be empathetic, professional, and concise (max 3-4 sentences).
    5. Do not use JSON or Markdown headers. Just chat.
    """

    try:
        if ACTIVE_AI_PROVIDER == 'mistral':
            client = Mistral(api_key=MISTRAL_API_KEY)
            resp = client.chat.complete(
                model="mistral-small-latest", 
                messages=[{"role": "user", "content": system_prompt}]
            )
            return resp.choices[0].message.content.strip()
        else:
            model = genai.GenerativeModel('gemini-2.0-flash')
            return model.generate_content(system_prompt).text.strip()
    except Exception as e:
        print(f"AI Error: {e}")
        return f"I have the data for {student_name}. How can I help?"

# ====================================================
#  3. PDF HELPER
# ====================================================
def generate_study_pdf(student_name, topic_name, content, is_question_bank=False):
    folder = "static/study_materials"
    prefix = "QuestionBank" if is_question_bank else "Plan"
    filename = f"{prefix}_{student_name}_{topic_name.replace(' ', '_')}_{int(time.time())}.pdf"
    filepath = os.path.join(folder, filename)
    
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    title = f"Practice: {topic_name}" if is_question_bank else f"Study Guide: {topic_name}"
    pdf.cell(0, 10, title, 0, 1, 'C')
    pdf.ln(5)
    
    pdf.set_font("Arial", "I", 12)
    pdf.cell(0, 10, f"For Student: {student_name}", 0, 1, 'L')
    pdf.ln(10)
    
    pdf.set_font("Arial", "", 12)
    clean_text = content.replace('**', '').replace('###', '').replace('*', '-')
    clean_text = clean_text.encode('latin-1', 'replace').decode('latin-1')
    pdf.multi_cell(0, 7, clean_text)
    
    pdf.output(filepath)
    return f"{BASE_URL}/{folder}/{filename}"

# ====================================================
#  4. MAIN CONTROLLER LOGIC
# ====================================================
def parent_chatbot_controller():
    data = request.json
    parent_id = data.get('parentId')
    user_msg = data.get('message', '').strip()
    session_id = data.get('sessionId') or str(uuid.uuid4())

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    response_text = ""
    action_data = None 
    
    try:
        # --- A. SESSION HANDLING ---
        cursor.execute("SELECT * FROM chat_sessions WHERE session_id=%s", (session_id,))
        session = cursor.fetchone()
        
        current_student_id = None
        if session:
            current_student_id = session['current_student_id']
        else:
            cursor.execute("INSERT INTO chat_sessions (session_id, parent_id, chat_history) VALUES (%s, %s, '[]')", (session_id, parent_id))
            conn.commit()

        # Add History
        chat_history = []
        chat_history.append({"role": "user", "msg": user_msg, "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})

        # --- B. CONTEXT GATHERING ---
        student_name = "your child"
        grade = "7"
        weak_topics = []
        strong_topics = []

        if current_student_id:
            # 1. Get Details
            cursor.execute("SELECT u.full_name, sp.class_grade FROM users u JOIN student_profiles sp ON u.user_id = sp.student_id WHERE u.user_id=%s", (current_student_id,))
            s_row = cursor.fetchone()
            if s_row:
                student_name = s_row['full_name']
                grade = s_row['class_grade']

            # 2. Get Performance
            cursor.callproc('sp_GetTopicPerformance', [current_student_id])
            for res in cursor.stored_results(): stats = res.fetchall()
            
            weak_topics = [t for t in stats if t['status'] == 'Weak']
            strong_topics = [t for t in stats if t['status'] == 'Strong']

        # ====================================================
        #  C. INTENT & EXECUTION LOGIC
        # ====================================================
        msg_lower = user_msg.lower()
        msg_words = re.sub(r'[^\w\s]', '', msg_lower).split()

        # ----------------------------------------------------
        # 1. ACTIONS (PDF / Questions / Test)
        # ----------------------------------------------------
        if 'pdf' in msg_words or 'guide' in msg_words or 'questions' in msg_words or 'test' in msg_words or 'assign' in msg_words:
            if current_student_id:
                # Detect Topic
                topic = "General Study"
                if "for" in user_msg:
                    topic = user_msg.split("for")[1].strip(" .?!")
                elif weak_topics:
                    topic = weak_topics[0]['topic_name'] 

                # --- SUB-ACTION: GENERATE PDF/QUESTIONS ---
                if 'pdf' in msg_words or 'guide' in msg_words or 'questions' in msg_words:
                    
                    is_q_bank = 'questions' in msg_words
                    prompt_type = "20 Multiple Choice Questions with Answers" if is_q_bank else "a structured Study Guide with definitions and examples"
                    
                    ai_prompt = f"Create {prompt_type} for a Grade {grade} student on: {topic}. No markdown."
                    
                    if ACTIVE_AI_PROVIDER == 'mistral':
                        client = Mistral(api_key=MISTRAL_API_KEY)
                        ai_content = client.chat.complete(model="mistral-small-latest", messages=[{"role": "user", "content": ai_prompt}]).choices[0].message.content
                    else:
                        model = genai.GenerativeModel('gemini-2.0-flash')
                        ai_content = model.generate_content(ai_prompt).text.strip()

                    url = generate_study_pdf(student_name, topic, ai_content, is_q_bank)
                    
                    response_text = f"I've prepared the {prompt_type} for {topic}. You can download it below. Shall I also assign a test for this?"
                    action_data = {"type": "pdf_download", "url": url}

                # --- SUB-ACTION: ASSIGN TEST ---
                elif 'assign' in msg_words or 'test' in msg_words:
                    cursor.callproc('sp_AssignTest', [current_student_id, parent_id, 1, 10, 20, 'medium', '2025-12-30', 'Remedial'])
                    conn.commit()
                    response_text = f"Done! A practice test for {topic} is now on {student_name}'s dashboard. Anything else?"

            else:
                response_text = "I need to know which student you are referring to first. Please type their name."

        # ----------------------------------------------------
        # 2. SELECT CHILD (Implicit or Explicit)
        # ----------------------------------------------------
        elif 'select' in msg_words or not current_student_id:
            cursor.execute("SELECT sp.student_id, u.full_name FROM student_profiles sp JOIN users u ON sp.student_id=u.user_id WHERE sp.parent_id=%s", (parent_id,))
            children = cursor.fetchall()
            
            # Name match
            found = next((c for c in children if c['full_name'].lower() in msg_lower), None)
            
            if found:
                current_student_id = found['student_id']
                cursor.execute("UPDATE chat_sessions SET current_student_id=%s WHERE session_id=%s", (current_student_id, session_id))
                
                # Fetch fresh stats for the newly selected child
                cursor.callproc('sp_GetTopicPerformance', [current_student_id])
                for res in cursor.stored_results(): stats = res.fetchall()
                weak_topics = [t for t in stats if t['status'] == 'Weak']
                strong_topics = [t for t in stats if t['status'] == 'Strong']
                
                # Generate AI Intro for this child
                response_text = generate_dynamic_response(found['full_name'], "7", weak_topics, strong_topics, "Tell me about them")
            else:
                if len(children) == 1:
                    # Auto-select if only 1 child
                    current_student_id = children[0]['student_id']
                    cursor.execute("UPDATE chat_sessions SET current_student_id=%s WHERE session_id=%s", (current_student_id, session_id))
                    response_text = generate_dynamic_response(children[0]['full_name'], "7", [], [], "Status check")
                else:
                    names = ", ".join([c['full_name'] for c in children])
                    response_text = f"I see multiple children: {names}. Who would you like to discuss? Just type their name."

        # ----------------------------------------------------
        # 3. GENERAL CONVERSATION / STATUS
        # ----------------------------------------------------
        else:
            response_text = generate_dynamic_response(student_name, grade, weak_topics, strong_topics, user_msg)

        conn.close()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "data": {
                "sessionId": session_id,
                "reply": response_text,
                "action": action_data
            }
        }), 200

    except Exception as e:
        return jsonify({"statuscode": 500, "isSuccess": False, "message": str(e)}), 500
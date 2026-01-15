import time
import json
import random
import mysql.connector
from ollama import Client as OllamaClient
from mistralai import Mistral
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold


# ==========================================
# 1. CONFIGURATION SECTION
# ==========================================


# --- CONTROL SWITCH (KEY FEATURE) ---
# Options: "gemini", "mistral_cloud", "ollama", or "hybrid"
# "hybrid" will randomly rotate between ALL three.
ACTIVE_PROVIDER = "mistral_cloud"


# --- TARGETS ---
TARGET_PER_SUBJECT = 1000


# --- DATABASE ---
DB_CONFIG = {
    'host': '116.193.134.6',      
    'port': 3306,                
    'user': 'lmysqluser',    
    'password': 'lenovo@429',
    'database': 'sof'
}


# --- A. MISTRAL CLOUD (Official API) ---
MISTRAL_API_KEY = "IotlgX9OC7gWRj0WqHuT5xdhT1LNkNne"
MISTRAL_CLOUD_MODEL = "mistral-small-latest"


# --- B. OLLAMA (Your VPS) ---
OLLAMA_HOST = "http://157.173.221.226:11434"
OLLAMA_MODEL = "mistral"


# --- C. GEMINI (Google) ---
GEMINI_API_KEY = "AIzaSyC8vJObb0iCn0fAHXxK7DYxJaqj-DD7Bxo"
GEMINI_MODEL = "gemini-2.5-flash"


# ==========================================
# 2. CLIENT INITIALIZATION
# ==========================================
# Mistral Init
try: mistral_cloud_client = Mistral(api_key=MISTRAL_API_KEY)
except: pass


# Ollama Init
try: ollama_client = OllamaClient(host=OLLAMA_HOST)
except: pass


# Gemini Init
genai.configure(api_key=GEMINI_API_KEY)
gemini_config = {"temperature": 0.7, "response_mime_type": "application/json"}
safety_settings = {
    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
}


# ==========================================
# 3. HELPER MAPPINGS
# ==========================================
TOPICS = {
    1: { 1: "Number System & Arithmetic", 2: "Algebra & Linear Equations", 3: "Geometry", 4: "Mensuration", 5: "Data Handling" },
    2: { 6: "Physics", 7: "Chemistry", 8: "Biology", 9: "Environmental Science" },
    3: { 10: "Grammar", 11: "Vocabulary", 12: "Reading Comprehension", 13: "Spoken & Written Expression" },
    4: { 14: "Current Affairs", 15: "India & The World", 16: "Science & Technology", 17: "Sports & Awards" },
    5: { 18: "Fundamentals of Computers", 19: "Hardware & Software", 20: "Internet & Networking", 21: "Latest Developments in IT" },
    6: { 22: "Patterns & Series", 23: "Coding-Decoding", 24: "Verbal Reasoning", 25: "Non-Verbal Reasoning" },
    7: { 26: "Hindi Grammar", 27: "Sangya", 28: "Sarvanam", 29: "Kriya", 30: "Visheshan", 31: "Vakya Sanrachna", 32: "Pathan Kaushal", 33: "Muhavare", 34: "Paryayvachi", 35: "Vartani", 36: "Ling Parivartan", 37: "Vachan Parivartan", 38: "Kaal", 39: "Shabd Nirman" }
}
DIFFICULTIES = ['easy', 'medium', 'hard']
CLASSES = list(range(1, 13))


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def get_existing_counts():
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT subject_id, COUNT(*) FROM questions_test GROUP BY subject_id")
        results = cursor.fetchall()
        counts = {subj_id: 0 for subj_id in TOPICS.keys()}
        for subj_id, count in results:
            counts[subj_id] = count
        return counts
    except: return {subj_id: 0 for subj_id in TOPICS.keys()}
    finally: conn.close()


def get_prompt(subject_id, topic_name, class_level, difficulty):
    lang = "in Hindi (Devanagari script)" if subject_id == 7 else "in English"
    return f"""
    Create 5 unique Olympiad Multiple Choice Questions {lang}.
    Context: Class {class_level}, Subject ID: {subject_id}, Topic: {topic_name}, Difficulty: {difficulty}
    Format: Strictly output a JSON Array with keys: "question_text", "option_a", "option_b", "option_c", "option_d", "correct_option" (A/B/C/D).
    """


# ==========================================
# 4. GENERATION FUNCTIONS
# ==========================================
def normalize_json(data):
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list): return v
        return [data]
    return data


def generate_mistral_cloud(sid, topic, cls, diff):
    try:
        res = mistral_cloud_client.chat.complete(
            model=MISTRAL_CLOUD_MODEL,
            messages=[{'role': 'user', 'content': get_prompt(sid, topic, cls, diff)}],
            response_format={"type": "json_object"}
        )
        data = json.loads(res.choices[0].message.content)
        return normalize_json(data), res.usage.prompt_tokens, res.usage.completion_tokens
    except Exception as e:
        print(f"   ⚠️ Mistral Cloud Error: {e}")
        return [], 0, 0


def generate_ollama(sid, topic, cls, diff):
    try:
        res = ollama_client.chat(
            model=OLLAMA_MODEL,
            messages=[{'role': 'user', 'content': get_prompt(sid, topic, cls, diff)}],
            format='json'
        )
        data = json.loads(res['message']['content'])
        return normalize_json(data), res.get('prompt_eval_count', 0), res.get('eval_count', 0)
    except Exception as e:
        print(f"   ⚠️ Ollama Error: {e}")
        return [], 0, 0


def generate_gemini(sid, topic, cls, diff):
    try:
        model = genai.GenerativeModel(GEMINI_MODEL, generation_config=gemini_config, safety_settings=safety_settings)
        res = model.generate_content(get_prompt(sid, topic, cls, diff))
        if not res.parts: return [], 0, 0
        data = json.loads(res.text)
        return normalize_json(data), res.usage_metadata.prompt_token_count, res.usage_metadata.candidates_token_count
    except Exception as e:
        print(f"   ⚠️ Gemini Error: {e}")
        return [], 0, 0


# ==========================================
# 5. SAVE FUNCTION (Insert -> SP Cleanup)
# ==========================================
def save_data(questions, sid, tid, cls, diff, in_tok, out_tok, model_name):
    if not questions: return 0
    conn = get_db_connection()
    cursor = conn.cursor()
   
    # Pre-prepared queries
    sql_check = "SELECT 1 FROM questions WHERE question_text = %s LIMIT 1"
   
    sql_insert = """
        INSERT INTO questions
        (subject_id, topic_id, question_text, option_a, option_b, option_c, option_d,
         correct_option, difficulty_level, class_grade, has_image, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, NOW())
    """
   
    saved_count = 0
    skipped_count = 0
   
    # 1. Insert Questions
    for q in questions:
        if not isinstance(q, dict) or 'question_text' not in q: continue
        q_text = q['question_text'].strip()
       
        try:
            # Python-side Pre-check (Optimization to save ID burning)
            cursor.execute(sql_check, (q_text,))
            if cursor.fetchone():
                skipped_count += 1
                continue


            vals = (
                sid, tid, q_text,
                q.get('option_a',''), q.get('option_b',''), q.get('option_c',''), q.get('option_d',''),
                q.get('correct_option','A'), diff, cls
            )
            cursor.execute(sql_insert, vals)
            saved_count += 1
           
        except Exception as e:
            print(f"   ⚠️ Insert Error: {e}")
   
    # 2. Insert Token History
    if saved_count > 0:
        try:
            sql_h = "INSERT INTO token_history (ai_model, input_tokens, output_tokens) VALUES (%s, %s, %s)"
            cursor.execute(sql_h, (model_name, in_tok, out_tok))
        except Exception as e:
            print(f"   ⚠️ Token History Error: {e}")


    # 3. Commit the inserts
    conn.commit()


    # ---------------------------------------------------------
    # 4. EXECUTE STORED PROCEDURE (CLEANUP)
    # ---------------------------------------------------------
    try:
        cursor.execute("CALL remove_question_duplicates()")
       
        # IMPORTANT: Consume results to prevent 'Unread result' errors
        for result in cursor.stored_results():
            pass
           
        conn.commit() # Commit the SP actions
        # print("   🧹 Stored Procedure executed.")
    except Exception as e:
        print(f"   ⚠️ SP Execution Error: {e}")


    conn.close()
   
    if skipped_count > 0:
        print(f"   (Skipped {skipped_count} known duplicates via Python check)")
       
    return saved_count


# ==========================================
# 6. MAIN LOOP
# ==========================================
if __name__ == "__main__":
    print(f"🚀 Starting Generator | Mode: {ACTIVE_PROVIDER}")
    print("📊 Checking existing counts...")
    subject_counts = get_existing_counts()
   
    while True:
        try:
            needed = [s for s, c in subject_counts.items() if c < TARGET_PER_SUBJECT]
            if not needed:
                print("🎉 All subjects completed!"); break
           
            sid = random.choice(needed)
            tid = random.choice(list(TOPICS[sid].keys()))
            topic = TOPICS[sid][tid]
            cls, diff = random.choice(CLASSES), random.choice(DIFFICULTIES)
           
            provider = ACTIVE_PROVIDER
            if provider == "hybrid":
                provider = random.choice(["gemini", "mistral_cloud", "ollama"])
           
            print(f"⚙️  [{provider.upper()}] Subj {sid} ({subject_counts[sid]}/{TARGET_PER_SUBJECT}) | {topic}...")
           
            start = time.time()
            questions = []
            in_tok, out_tok = 0, 0
            model_used = "unknown"


            if provider == "gemini":
                model_used = GEMINI_MODEL
                questions, in_tok, out_tok = generate_gemini(sid, topic, cls, diff)
            elif provider == "mistral_cloud":
                model_used = MISTRAL_CLOUD_MODEL
                questions, in_tok, out_tok = generate_mistral_cloud(sid, topic, cls, diff)
            elif provider == "ollama":
                model_used = f"ollama-{OLLAMA_MODEL}"
                questions, in_tok, out_tok = generate_ollama(sid, topic, cls, diff)
           
            if questions:
                saved = save_data(questions, sid, tid, cls, diff, in_tok, out_tok, model_used)
                subject_counts[sid] += saved
                print(f"   ✅ Saved {saved} | History: {in_tok} in / {out_tok} out")
            else:
                print(f"   ⚠️ No data from {provider}")
               
            time.sleep(1.0)
           
        except KeyboardInterrupt: break
        except Exception as e: print(f"❌ Loop Error: {e}"); time.sleep(3)

 
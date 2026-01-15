 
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


# --- CONTROL SWITCH ---
# Options: "gemini", "mistral_cloud", "ollama", or "hybrid"
# "hybrid" will randomly rotate between ALL three to avoid rate limits.
ACTIVE_PROVIDER = "ollama"


# --- DATABASE CREDENTIALS ---
DB_CONFIG =   {
    'host': '116.193.134.6',      
    'port': 3306,                
    'user': 'lmysqluser',    
    'password': 'lenovo@429',
    'database': 'sof'
}


# --- TARGET LIMITS ---
TARGET_PER_SUBJECT = 15000


# ------------------------------------------
# A. MISTRAL CLOUD SETTINGS (Official API)
# ------------------------------------------
# Mistral Api Key
MISTRAL_API_KEY = "IotlgX9OC7gWRj0WqHuT5xdhT1LNkNne"
MISTRAL_CLOUD_MODEL = "mistral-small-latest"


# ------------------------------------------
# B. OLLAMA SETTINGS (Your Host)
# ------------------------------------------
OLLAMA_HOST = "http://157.173.221.226:11434"
OLLAMA_MODEL = "mistral"  # Ensure 'mistral' is pulled on your server


# ------------------------------------------
# C. GEMINI SETTINGS (Google)
# ------------------------------------------
# Gemini Api Key and Model
GEMINI_API_KEY = "AIzaSyDsLiOMcg_M9gzsO3yv1pTlABotKjNZyvg"
MODEL = "gemini-2.5-flash"


# ==========================================
# 2. CLIENT INITIALIZATION
# ==========================================


# 1. Init Mistral Cloud
try:
    mistral_cloud_client = Mistral(api_key=MISTRAL_API_KEY)
except Exception as e:
    print(f"⚠️ Failed to init Mistral Cloud: {e}")


# 2. Init Ollama (Your VPS)
try:
    ollama_client = OllamaClient(host=OLLAMA_HOST)
except Exception as e:
    print(f"⚠️ Failed to init Ollama: {e}")


# 3. Init Gemini
genai.configure(api_key=GEMINI_API_KEY)
gemini_config = {
    "temperature": 0.7,
    "response_mime_type": "application/json"
}
safety_settings = {
    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
}


# ==========================================
# 3. CONSTANTS & MAPPINGS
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


# ==========================================
# 4. HELPER FUNCTIONS
# ==========================================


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
    except Exception as e:
        print(f"⚠️ DB Count Error: {e}")
        return {subj_id: 0 for subj_id in TOPICS.keys()}
    finally:
        conn.close()


def get_prompt(subject_id, topic_name, class_level, difficulty):
    lang = "in Hindi (Devanagari script)" if subject_id == 7 else "in English"
    return f"""
    Create 5 unique Olympiad Multiple Choice Questions {lang}.
    Context: Class {class_level}, Subject ID: {subject_id}, Topic: {topic_name}, Difficulty: {difficulty}
    Format: Strictly output a JSON Array with keys: "question_text", "option_a", "option_b", "option_c", "option_d", "correct_option" (A/B/C/D).
    """


# ==========================================
# 5. GENERATION FUNCTIONS
# ==========================================


def generate_mistral_cloud(sid, topic, cls, diff):
    """Uses Official Mistral API"""
    try:
        res = mistral_cloud_client.chat.complete(
            model=MISTRAL_CLOUD_MODEL,
            messages=[{'role': 'user', 'content': get_prompt(sid, topic, cls, diff)}],
            response_format={"type": "json_object"}
        )
        data = json.loads(res.choices[0].message.content)
        # Normalize: if dict wrapping list, extract list
        if isinstance(data, dict):
            for v in data.values():
                if isinstance(v, list): return v
            return [data]
        return data
    except Exception as e:
        print(f"   ⚠️ Mistral Cloud Error: {e}")
        return []


def generate_ollama(sid, topic, cls, diff):
    """Uses Your Custom Ollama Host"""
    try:
        res = ollama_client.chat(
            model=OLLAMA_MODEL,
            messages=[{'role': 'user', 'content': get_prompt(sid, topic, cls, diff)}],
            format='json'
        )
        data = json.loads(res['message']['content'])
        # Normalize
        if isinstance(data, dict):
            for v in data.values():
                if isinstance(v, list): return v
            return [data]
        return data
    except Exception as e:
        print(f"   ⚠️ Ollama Error: {e}")
        return []


def generate_gemini(sid, topic, cls, diff):
    """Uses Google Gemini API"""
    try:
        model = genai.GenerativeModel(GEMINI_MODEL, generation_config=gemini_config, safety_settings=safety_settings)
        res = model.generate_content(get_prompt(sid, topic, cls, diff))
        if not res.parts: return []
        data = json.loads(res.text)
        if isinstance(data, dict):
            for v in data.values():
                if isinstance(v, list): return v
            return [data]
        return data
    except Exception as e:
        print(f"   ⚠️ Gemini Error: {e}")
        return []


def save_to_db(questions, sid, tid, cls, diff):
    if not questions: return 0
    conn = get_db_connection()
    cursor = conn.cursor()
    sql = """INSERT INTO questions_test (subject_id, topic_id, question_text, option_a, option_b, option_c, option_d, correct_option, difficulty_level, class_grade, has_image, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, NOW())"""
   
    count = 0
    for q in questions:
        # Basic validation
        if not isinstance(q, dict) or 'question_text' not in q: continue
       
        vals = (
            sid, tid,
            q['question_text'],
            q.get('option_a',''), q.get('option_b',''), q.get('option_c',''), q.get('option_d',''),
            q.get('correct_option','A'),
            diff, cls
        )
        try:
            cursor.execute(sql, vals)
            count += 1
        except Exception: pass
       
    conn.commit()
    conn.close()
    return count


# ==========================================
# 6. MAIN LOOP
# ==========================================
if __name__ == "__main__":
    print(f"🚀 Starting Hybrid Generator (Mistral Cloud + Ollama + Gemini)")
    print(f"🌐 Ollama Host: {OLLAMA_HOST}")
    print("📊 Checking existing DB counts...")
   
    subject_counts = get_existing_counts()
   
    while True:
        try:
            # 1. Identify needed subjects
            needed = [s for s, c in subject_counts.items() if c < TARGET_PER_SUBJECT]
            if not needed:
                print("🎉 All subjects completed!"); break
           
            # 2. Select Context
            sid = random.choice(needed)
            tid = random.choice(list(TOPICS[sid].keys()))
            topic = TOPICS[sid][tid]
            cls, diff = random.choice(CLASSES), random.choice(DIFFICULTIES)
           
            # 3. Choose Provider
            provider = ACTIVE_PROVIDER
            if provider == "hybrid":
                provider = random.choice(["gemini", "mistral_cloud", "ollama"])
           
            print(f"⚙️  [{provider.upper()}] Subj {sid} ({subject_counts[sid]}/{TARGET_PER_SUBJECT}) | {topic}...")
           
            # 4. Generate
            questions = []
            start = time.time()
           
            if provider == "gemini":
                questions = generate_gemini(sid, topic, cls, diff)
            elif provider == "mistral_cloud":
                questions = generate_mistral_cloud(sid, topic, cls, diff)
            elif provider == "ollama":
                questions = generate_ollama(sid, topic, cls, diff)
           
            # 5. Save
            if questions:
                saved = save_to_db(questions, sid, tid, cls, diff)
                subject_counts[sid] += saved
                print(f"   ✅ Saved {saved} in {time.time()-start:.2f}s")
            else:
                print(f"   ⚠️ No data from {provider}")
               
            # 6. Sleep
            time.sleep(1.0)
           
        except KeyboardInterrupt: break
        except Exception as e: print(f"❌ Loop Error: {e}"); time.sleep(3)




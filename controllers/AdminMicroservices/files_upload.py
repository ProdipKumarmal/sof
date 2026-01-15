import os
import re
import json
import time
import fitz
from PIL import Image
import mysql.connector
import google.generativeai as genai
from werkzeug.utils import secure_filename
from config import GEMINI_API_KEY, MYSQL_CONFIG 
from flask import Flask, request, jsonify, send_from_directory

genai.configure(api_key=GEMINI_API_KEY)

DB_CONFIG = MYSQL_CONFIG

# Folder Setup
UPLOAD_FOLDER = 'static/full_uploads'
CROP_FOLDER = 'static/diagram_crops'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(CROP_FOLDER, exist_ok=True)

# Example: path of the uploaded file present in container (for quick local test)
# (Developer note: this path was provided in the conversation history)
SAMPLE_UPLOADED_FILE_PATH = "/mnt/data/6c4de472-fac9-4b52-91be-86ea58386cb3.png"

# --- SYSTEM PROMPT ---
SYSTEM_PROMPT = """
You are an Educational Content AI. Analyze the image provided.
It may contain ONE or MULTIPLE questions.

1. TASK: Extract ALL questions visible on this page.
2. OUTPUT FORMAT: Return a JSON ARRAY of objects.
    Structure:
    [
      {
        "question_text": "...",
        "option_a": "...", "option_b": "...", "option_c": "...", "option_d": "...",
        "correct_option": "A",
        "difficulty_level": "medium",
        "class_grade": 12,
        "diagram_coordinates": [ymin, xmin, ymax, xmax] 
      }
    ]

3. RULES:
    - CORRECT OPTION: If marked, use it. If not, SOLVE IT. Must be A, B, C, or D.
    - DIAGRAM: If a question has a figure/graph, return coordinates [ymin, xmin, ymax, xmax] (0-100 scale). Else null.
    - TEXT: Extract exactly as visible.
"""

# --- HELPERS ---

def get_db():
    """Return a fresh MySQL connection using MYSQL_CONFIG from config.py"""
    # NOTE: In a production environment, you should use a connection pool.
    return mysql.connector.connect(**DB_CONFIG)

def convert_pdf_page_to_image(doc, page_num):
    """Converts a specific PDF page to an image and returns saved path."""
    page = doc.load_page(page_num)
    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
    output_filename = f"page_{page_num}_{int(time.time())}.png"
    output_path = os.path.join(UPLOAD_FOLDER, output_filename)
    pix.save(output_path)
    return output_path

def crop_diagram(image_path, coords):
    """Crops image based on AI coordinates (coords in 0-100 %)."""
    try:
        img = Image.open(image_path)
        w, h = img.size
        ymin, xmin, ymax, xmax = coords

        left = (xmin / 100) * w
        top = (ymin / 100) * h
        right = (xmax / 100) * w
        bottom = (ymax / 100) * h

        if left >= right or top >= bottom:
            return None

        img_cropped = img.crop((left, top, right, bottom))
        filename = f"crop_{int(time.time())}_{int(left)}.png"
        save_path = os.path.join(CROP_FOLDER, filename)
        img_cropped.save(save_path)

        return f"static/diagram_crops/{filename}"
    except Exception as e:
        print(f"Crop Error: {e}")
        return None

 

def normalize_text_for_check(text: str) -> str:
    """
    Normalize question text:
    - remove leading numbering like 1. , 12), (3), 4-
    - remove leading option markers like a., b), c-, (d)
    - collapse whitespace
    - lowercase
    """
    if not text:
        return ""

    import re

    # Remove leading numbering (1., 2), (3), 4-, 5 )
    text = re.sub(r'^\s*(\(?\d+\)?[\.\-\)])\s*', '', text, flags=re.IGNORECASE)

    # Remove leading option-style prefixes (a., b), c-, (d), etc.)
    text = re.sub(r'^\s*\(?[a-dA-D]\)?[\.\-\)]\s*', '', text, flags=re.IGNORECASE)

    # Replace CR/LF & reduce spaces
    text = text.replace('\r', ' ').replace('\n', ' ')
    text = ' '.join(text.split()).strip()

    return text.lower()


# --- DATABASE OPERATIONS ---

def save_questions_to_db(questions_list, image_path_used_for_crop, topic_id, subject_id, class_grade):
    """
    Upsert logic: if a question exists with exact (subject_id, topic_id, question_text) we update,
    otherwise we insert. Returns counts: (inserted_count, updated_count)
    """
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    inserted_count = 0
    updated_count = 0

    for q_data in questions_list:
        try:
            raw_text = q_data.get('question_text')
            if not raw_text:
                continue

            # Normalize / strip for identity check
            q_text = normalize_text_for_check(raw_text)

            # Extract Class Grade (default to 12)
            class_grade = q_data.get('class_grade', 12)

            # Clean Correct Option
            correct = q_data.get('correct_option', 'A')
            correct = str(correct).upper().strip()[0] if correct else 'A'
            if correct not in ['A', 'B', 'C', 'D']:
                correct = 'A'

            # Diagram Handling
            diagram_url = None
            has_image = 0
            if q_data.get('diagram_coordinates'):
                diagram_url = crop_diagram(image_path_used_for_crop, q_data['diagram_coordinates'])
                if diagram_url:
                    has_image = 1

            # Options and difficulty
            opt_a = q_data.get('option_a', '').strip()
            opt_b = q_data.get('option_b', '').strip()
            opt_c = q_data.get('option_c', '').strip()
            opt_d = q_data.get('option_d', '').strip()
            # diff = q_data.get('difficulty_level', 'medium')
            # Difficulty validation
            diff = q_data.get('difficulty_level', '').strip().lower()
            if diff not in ['easy', 'medium', 'hard']:
                diff = 'medium'


            # CHECK existence using normalized text and subject/topic
            check_sql = """
                SELECT question_id FROM questions 
                WHERE question_text = %s 
                  AND subject_id = %s 
                  AND topic_id = %s
            """
            # Note: We use the normalized q_text for checking but may want to
            # use the raw text for insertion depending on DB schema design. 
            # Sticking to normalized text insertion as per the original intent (q_text)
            cursor.execute(check_sql, (q_text, subject_id, topic_id))
            existing = cursor.fetchone()

            if existing:
                # UPDATE EXISTING
                update_sql = """
                    UPDATE questions SET 
                        option_a = %s, 
                        option_b = %s, 
                        option_c = %s, 
                        option_d = %s, 
                        correct_option = %s, 
                        difficulty_level = %s, 
                        class_grade = %s, 
                        has_image = %s, 
                        diagram_url = %s,
                        updated_at = NOW()
                    WHERE question_id = %s
                """
                vals = (opt_a, opt_b, opt_c, opt_d, correct, diff, class_grade, has_image, diagram_url, existing['question_id'])
                cursor.execute(update_sql, vals)
                updated_count += 1
            else:
                # INSERT NEW
                insert_sql = """
                    INSERT INTO questions 
                    (subject_id, topic_id, question_text, option_a, option_b, option_c, option_d, 
                     correct_option, difficulty_level, class_grade, has_image, diagram_url, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
                """
                vals = (subject_id, topic_id, q_text, opt_a, opt_b, opt_c, opt_d, correct, diff, class_grade, has_image, diagram_url)
                cursor.execute(insert_sql, vals)
                inserted_count += 1

        except Exception as e:
            print(f"Skipping question due to DB error: {e}")
            continue

    conn.commit()
    cursor.close()
    conn.close()
    return inserted_count, updated_count

def run_duplicate_cleanup():
    """
    Calls the stored procedure remove_question_duplicates() that must exist in the DB.
    """
    conn = None
    cursor = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.callproc("remove_question_duplicates")
        conn.commit()
        print("remove_question_duplicates() executed successfully.")
    except Exception as e:
        print("Error running SP remove_question_duplicates:", e)

# --- MAIN API ROUTE ---
def process_file_controller():
    if 'file' not in request.files:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "No file part in the request",
            "data": None
        }), 400

    file = request.files['file']
    if file.filename == '':
         return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "No selected file",
            "data": None
        }), 400

    # Capture Form Data (Default to 1 if not provided)
    try:
        topic_id = int(request.form.get('topic_id', 1))
        subject_id = int(request.form.get('subject_id', 1))
        class_grade = int(request.form.get('class_grade', 12))

    except ValueError:
        return jsonify({
            "statuscode": 400,
            "isSuccess": False,
            "message": "Invalid topic_id, subject_id and class_grade provided",
            "data": None
        }), 400


    filename = secure_filename(file.filename)
    file_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(file_path)

    total_inserted = 0
    total_updated = 0
    model = genai.GenerativeModel('gemini-2.5-flash')

    try:
        # SCENARIO A: PDF (Multi-Page)
        if filename.lower().endswith('.pdf'):
            doc = fitz.open(file_path)
            print(f"PDF loaded. Total pages: {len(doc)}")

            for page_num in range(len(doc)):
                print(f"Processing Page {page_num + 1}...")
                page_img_path = convert_pdf_page_to_image(doc, page_num)

                img_file = Image.open(page_img_path)
                response = model.generate_content([SYSTEM_PROMPT, img_file])

                # --- FIX: Robust JSON Extraction ---
                txt = response.text.strip()
                
                # Look for Markdown code block delimiters
                if txt.startswith("```json"):
                    txt = txt.split("```json", 1)[-1]
                if txt.endswith("```"):
                    txt = txt.rsplit("```", 1)[0]
                    
                txt = txt.strip()
                # --- END FIX ---

                try:
                    data = json.loads(txt)
                    if isinstance(data, dict):
                        data = [data]

                    ins, upd = save_questions_to_db(data, page_img_path, topic_id, subject_id, class_grade)

                    total_inserted += ins
                    total_updated += upd

                except json.JSONDecodeError:
                    print(f"Error: AI response is not valid JSON on page {page_num + 1}. Raw output: {response.text}")
                except Exception as e:
                    print(f"Error processing question data for page {page_num + 1}: {e}")

            doc.close()
        else:
            # SCENARIO B: Single Image
            img_file = Image.open(file_path)
            response = model.generate_content([SYSTEM_PROMPT, img_file])

            # --- FIX: Robust JSON Extraction ---
            txt = response.text.strip()
            
            if txt.startswith("```json"):
                txt = txt.split("```json", 1)[-1]
            if txt.endswith("```"):
                txt = txt.rsplit("```", 1)[0]
                
            txt = txt.strip()
            # --- END FIX ---
            
            try:
                data = json.loads(txt)
                if isinstance(data, dict):
                    data = [data]

                ins, upd = save_questions_to_db(data, file_path, topic_id, subject_id, class_grade)

                total_inserted += ins
                total_updated += upd
            except json.JSONDecodeError:
                 print(f"Error: AI response is not valid JSON. Raw output: {response.text}")
                 raise Exception("AI did not return valid JSON.") # Re-raise to trigger error response

        # === After all insert/update operations complete, call SP to remove duplicates ===
        run_duplicate_cleanup()

        return jsonify({
            "statuscode": 200,
            "isSuccess": True,
            "message": "Processing Complete",
            "data": {
                "inserted": total_inserted,
                "updated": total_updated,
                "topic_id": topic_id,
                "subject_id": subject_id,
                "class_grade": class_grade
            }
        })
    except Exception as e:
        print(f"Critical Error: {e}")
        return jsonify({
            "statuscode": 500,
            "isSuccess": False,
            "message": f"Critical Error during file processing: {str(e)}",
            "data": None
        }), 500

def serve_image_controller(filename):
    return send_from_directory(CROP_FOLDER, filename)
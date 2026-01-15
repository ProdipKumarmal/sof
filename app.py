from flask import Flask
from flask_cors import CORS
from controllers.AuthMicroservices.login import login_controller
from flask import send_from_directory as flask_send_from_directory
from controllers.ParentsMicroservices.register import register_controller
from controllers.ParentsMicroservices.add_child import add_child_controller
from controllers.AdminMicroservices.add_parent import add_parent_controller
from controllers.ChildMicroservices.generate_test import generate_controller
from controllers.AdminMicroservices.get_parents import get_parents_controller
from controllers.ChildMicroservices.fetch_tests import fetch_tests_controller
from controllers.AssessmentMicroservices.submit import submit_test_controller
from controllers.ParentsMicroservices.ai_chat import parent_chatbot_controller
from controllers.ParentsMicroservices.assign_test import assign_test_controller
from controllers.CommonFeatuersMicroservices.subjects import subjects_controller
from controllers.ParentsMicroservices.delete_child import delete_child_controller
from controllers.AssessmentMicroservices.save_answer import save_answer_controller
from controllers.AdminMicroservices.edit_child_details import edit_child_controller
# from controllers.AssessmentMicroservices.final_submit import final_submit_controller
from controllers.AdminMicroservices.admin_add_child import admin_add_child_controller
from controllers.AdminMicroservices.edit_parent_details import edit_parent_controller
from controllers.ChildMicroservices.smart_study_ai_insight import smart_study_controller
from controllers.ParentsMicroservices.get_child_details import get_child_details_controller
from controllers.AdminMicroservices.dashboard_for_students import admin_dashboard_controller
from controllers.AdminMicroservices.dashboard_for_parents import parents_management_controller
from controllers.AdminMicroservices.get_subject_and_topic import get_study_metadata_controller
from controllers.ParentsMicroservices.update_child_details import update_child_details_controller
from controllers.AssessmentMicroservices.start_assessment_user_block import start_test_controller
from controllers.ParentsMicroservices.performance_monitor import get_dashboard_analytics_controller
from controllers.ChildMicroservices.self_practices_dashboard import get_self_practice_stats_controller
from controllers.AdminMicroservices.files_upload import process_file_controller, serve_image_controller
from controllers.AssessmentMicroservices.start_assessment_fetch_question import start_dynamic_assessment_controller
from controllers.AdminMicroservices.assign_test_by_admin import get_admin_users_controller, get_students_name_controller



app = Flask(__name__)
CORS(app)

AUTH_MICROSERVICES_URL = '/AuthMicroservices'
ADMIN_MICROSERVICES_URL = '/AdminMicroservices'
CHILD_MICROSERVICES_URL = '/ChildMicroservices'
PARENTS_MICROSERVICES_URL = '/ParentsMicroservices'
ASSESSMENT_MICROSERVICES_URL = '/AssessmentMicroservices'
COMMON_FEATURS_MICROSERVICES_URL = '/CommonFeatuersMicroservices'


# Path to PIC folder
PIC_FOLDER = r"D:\Project_Backend_2025\Science Olympiad Foundation (SOF)_2025\SOF\pic"



@app.route("/")
def hello_world():
    return 'SOF Working Fine'

@app.route('/pic/<path:filename>')
def serve_pic(filename):
    return flask_send_from_directory(PIC_FOLDER, filename)

# Login for both Parent and child
@app.route(AUTH_MICROSERVICES_URL + '/login', methods=['POST'])
def login():
    return login_controller()


# 
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

# Parents Registration
@app.route(PARENTS_MICROSERVICES_URL + '/register', methods=['POST'])
def register():
    return register_controller()

# Parent add child
@app.route(PARENTS_MICROSERVICES_URL + '/add_child', methods=['POST'])
def add_child():
    return add_child_controller()

# Get child details/dashboard
@app.route(PARENTS_MICROSERVICES_URL + '/get_child_details', methods=['POST'])
def get_child_details():
    return get_child_details_controller()

# Update child details/dashboard
@app.route(PARENTS_MICROSERVICES_URL + '/update_child_details', methods=['POST'])
def update_child_details():
    return update_child_details_controller()

# Assign test    
@app.route(PARENTS_MICROSERVICES_URL + '/assign_test', methods=['POST'])
def assign_test():
    return assign_test_controller()

# Chat
@app.route(PARENTS_MICROSERVICES_URL + '/smart_assistant', methods=["POST"])
def parent_chatbot():
    return parent_chatbot_controller()

# Performane Monitor
@app.route(PARENTS_MICROSERVICES_URL + '/performance_monitor/<int:student_id>', methods=['GET'])
def get_dashboard_analytics(student_id):
    return get_dashboard_analytics_controller(student_id)

# delete child
@app.route(PARENTS_MICROSERVICES_URL + '/delete_child', methods=["DELETE"])
def delete_child():
    return delete_child_controller()
        


# Common for both
@app.route(COMMON_FEATURS_MICROSERVICES_URL + '/subjects', methods=['GET'])
def subjects():
    return subjects_controller()

# Common for both
@app.route(CHILD_MICROSERVICES_URL + '/generate_test', methods=['POST'])
def generate():
    return generate_controller()

# Child
@app.route(CHILD_MICROSERVICES_URL + '/test_result', methods=['POST'])
def fetch_all_tests():
    return fetch_tests_controller()

# Ai Insight
@app.route(CHILD_MICROSERVICES_URL + '/ai_insights/<int:student_id>', methods=['GET'])
def get_smart_study_insights(student_id):
    return smart_study_controller(student_id) 

# dashboard
@app.route(CHILD_MICROSERVICES_URL + '/self_practice_dashboard/<int:student_id>', methods=['GET'])
def self_practice_dashboard(student_id):
    return get_self_practice_stats_controller(student_id)
           



# Child assessment start
@app.route(ASSESSMENT_MICROSERVICES_URL + '/start_assessment', methods=['POST']) 
def start_test():
    return start_test_controller()

# Assessment Submit
@app.route(ASSESSMENT_MICROSERVICES_URL + '/submit', methods=['POST'])
def submit_test():
    return submit_test_controller()

# Question Fetch
@app.route(ASSESSMENT_MICROSERVICES_URL + '/fetch_question', methods=['POST'])
def start_dynamic_assessment():
    return start_dynamic_assessment_controller()

# Answer Save
@app.route(ASSESSMENT_MICROSERVICES_URL + '/save_answer', methods=['POST'])
def save_answer():
    return save_answer_controller()      

# # Final Submit
# @app.route(ASSESSMENT_MICROSERVICES_URL + '/submit-final', methods=['POST'])
# def final_submit():
#     return final_submit_controller()        



# Admin
@app.route('/static/diagram_crops/<path:filename>')
def send_from_directory():
    return serve_image_controller()

# Admin Question Files Upload
@app.route(ADMIN_MICROSERVICES_URL + '/upload_process', methods=['POST'])
def process_file():
    return process_file_controller()

# Admin Assign Test
@app.route(ADMIN_MICROSERVICES_URL + '/assign_test_admin', methods=["POST"])
def get_admin_users():
    return get_admin_users_controller()

#  admin get student list
@app.route(ADMIN_MICROSERVICES_URL + '/students_list', methods=['GET'])
def get_students_name():
    return get_students_name_controller()    

# Admin Add Parent
@app.route(ADMIN_MICROSERVICES_URL + '/admin_add_parent', methods=["POST"])
def add_parent():
    return add_parent_controller()

# Parents Dashboard
@app.route(ADMIN_MICROSERVICES_URL + '/admin_parents_dashboard', methods=['GET'])
def get_parents_management():
    return parents_management_controller()

# Students Dashboard
@app.route(ADMIN_MICROSERVICES_URL + '/admin_students_dashboard', methods=['GET'])
def get_admin_dashboard():
    return admin_dashboard_controller()

# get subject & topic name
@app.route(ADMIN_MICROSERVICES_URL + '/study_metadata', methods=['POST'])
def get_study_metadata():
    return get_study_metadata_controller()  

# Edit Poarent
@app.route(ADMIN_MICROSERVICES_URL + '/edit_parent', methods=['PUT'])
def edit_parent():
    return edit_parent_controller()
    
# Edit Child
@app.route(ADMIN_MICROSERVICES_URL + '/edit_child', methods=['PUT'])
def edit_child():
    return edit_child_controller()

# Admin add child
@app.route(ADMIN_MICROSERVICES_URL + '/admin_add_child', methods=['POST'])
def admin_add_child():
    return admin_add_child_controller()

# Get parents list
@app.route(ADMIN_MICROSERVICES_URL + '/fetch_parents', methods=['GET'])
def get_parents():
    return get_parents_controller()       



if __name__ == "__main__":  
    app.run(host="0.0.0.0", port=3019, debug=True)

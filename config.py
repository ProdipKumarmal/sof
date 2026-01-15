# Database Credential
MYSQL_CONFIG = {
    'host': '116.193.134.6',       
    'port': 3306,                
    'user': 'lmysqluser',     
    'password': 'lenovo@429', 
    'database': 'sof' 
}

# Base Uri
BASE_URL = "http://122.163.121.176:3019"

# JWT Tocken Credential
JWT_SECRET_KEY = "super_secret_key_123"       
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_MINUTES = 240 

# Gemini Api Key and Model
GEMINI_API_KEY = "AIzaSyAX_lEgZTMNDIuZaIQ0N9O3HEX1GPpwPYs"
MODEL = "gemini-2.5-flash"

# Local Ollama API (for mistral_local)
MISTRAL_API_URL  = "http://localhost:11434/api/generate"
MISTRAL_LOCAL_MODEL = "mistral"
# ==========================================
# 3. AI PROVIDER CONTROL SWITCH
# ==========================================
# Options:
#   "gemini"  -> Uses only Google Gemini
#   "mistral" -> Uses only Mistral Cloud API
#   "local"   -> Uses your Local Ollama (Mistral/Llama)
#   "hybrid"  -> Randomly rotates between all three
ACTIVE_AI_PROVIDER = "local"

 
# Mistral Api Key
MISTRAL_API_KEY = "IotlgX9OC7gWRj0WqHuT5xdhT1LNkNne"
MISTRAL_MODEL = "mistral-small-latest"
# gemini , mistral
# ACTIVE_AI_PROVIDER = "mistral"

# Email Credential
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USER = "aiinhome62@gmail.com"
EMAIL_PASSWORD = "asoc bbbv rndk gfci"

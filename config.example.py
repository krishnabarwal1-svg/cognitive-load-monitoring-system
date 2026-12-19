# ==========================================
# COGNITIVE LOAD MONITORING SYSTEM
# Configuration File (example)
#
# Copy this file to config.py and fill in your own values.
# config.py is listed in .gitignore so your keys stay private.
# ==========================================

# Gemini API key (create one at https://aistudio.google.com/apikey)
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"

# Firebase Realtime Database URL
FIREBASE_DATABASE_URL = "YOUR_FIREBASE_DATABASE_URL"

# Gemini model used for the analysis
GEMINI_MODEL = "gemini-3.8-flash"

# Firebase service account JSON file (download from Firebase console)
FIREBASE_CREDENTIALS_FILE = "firebase_config.json"

# Firebase node containing sensor readings
FIREBASE_DATA_PATH = "sensor_data"

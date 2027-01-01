import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_FILE = os.environ.get("WORDS_FILE", os.path.join(BASE_DIR, "words.json"))
DB_FILE = os.environ.get("WORDS_DB", os.path.join(BASE_DIR, "words.db"))

API_HOST = os.environ.get("API_HOST", "127.0.0.1")
API_PORT = int(os.environ.get("API_PORT", "8000"))
API_BASE_URL = "http://" + API_HOST + ":" + str(API_PORT)
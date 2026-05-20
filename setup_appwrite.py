import os, requests
from dotenv import load_dotenv
load_dotenv()

ENDPOINT = os.getenv('APPWRITE_ENDPOINT')
PROJECT_ID = os.getenv('APPWRITE_PROJECT_ID')
API_KEY = os.getenv('APPWRITE_API_KEY')
HEADERS = {'X-Appwrite-Project': PROJECT_ID, 'X-Appwrite-Key': API_KEY, 'Content-Type': 'application/json'}

resp = requests.post(f"{ENDPOINT}/databases/video_platform/collections", headers=HEADERS, json={'collectionId': 'comments', 'name': 'Comments', 'permissions': ['read("any")', 'write("any")']})
print("Collection:", "✅" if resp.status_code in [200,201] else "exists")

attrs = [('video_id', 50), ('user_id', 50), ('username', 50), ('comment', 2000), ('created_at', 50)]
for key, size in attrs:
    resp = requests.post(f"{ENDPOINT}/databases/video_platform/collections/comments/attributes/string", headers=HEADERS, json={'key': key, 'size': size, 'required': True})
    print(f"  {key}:", "✅" if resp.status_code in [200,201,202] else "exists")
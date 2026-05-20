import os, requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = os.getenv('APPWRITE_ENDPOINT', 'https://cloud.appwrite.io/v1')
PROJECT_ID = os.getenv('APPWRITE_PROJECT_ID', '6a0cb7c4001f283c4dbe')
API_KEY = os.getenv('APPWRITE_API_KEY', 'standard_28a3bbea688ced4fbc172b830e307d69a8a482f5c08b3142af9917f845cb2e059b3cd6a97ea34d40ce3e1464ea3c91f4c936c61c3ca964bcea6eb8a97851ab877f70a8cbb984e99108ed37062d98b7f131e979e80e3b59b70fc67836dd67ef173b9c2f971862b976461fa125d9915408b24163aa3fa1e51c3e6374fec2223929')

HEADERS = {
    'X-Appwrite-Project': PROJECT_ID,
    'X-Appwrite-Key': API_KEY,
    'Content-Type': 'application/json'
}

DATABASE_ID = 'video_platform'
VIDEOS_COLLECTION = 'videos'
COMMENTS_COLLECTION = 'comments'

class SimpleDB:
    def __init__(self):
        print(f"🔗 Appwrite: {ENDPOINT}")
        print(f"📦 Database: {DATABASE_ID}")
        self.check_connection()
    
    def check_connection(self):
        try:
            resp = requests.get(f"{ENDPOINT}/databases/{DATABASE_ID}", headers=HEADERS, timeout=10)
            if resp.status_code == 200:
                print("✅ Appwrite متصل")
            else:
                print(f"⚠️ Status: {resp.status_code}")
        except Exception as e:
            print(f"❌ فشل: {e}")
    
    def add_video(self, title, url, filename):
        print(f"\n📤 حفظ الفيديو: {title}")
        
        # Only include fields that exist in the collection
        video_data = {
            'title': title,
            'url': url,
            'filename': filename,
            'views': 0,
            'likes': 0,
            'date': datetime.now().strftime('%Y-%m-%d %H:%M')
        }
        
        data = {
            'documentId': 'unique()',
            'data': video_data
        }
        
        try:
            resp = requests.post(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{VIDEOS_COLLECTION}/documents",
                headers=HEADERS,
                json=data,
                timeout=15
            )
            
            print(f"   Status: {resp.status_code}")
            
            if resp.status_code in [200, 201]:
                doc = resp.json()
                print(f"   ✅ ID: {doc['$id']}")
                return {
                    'id': doc['$id'],
                    'title': title,
                    'url': url,
                    'filename': filename,
                    'date': datetime.now().strftime('%Y-%m-%d %H:%M'),
                    'views': 0,
                    'likes': 0
                }
            else:
                print(f"   ❌ Error: {resp.text[:200]}")
                return None
                
        except Exception as e:
            print(f"   ❌ Exception: {e}")
            return None
    
    def get_all_videos(self):
        try:
            resp = requests.get(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{VIDEOS_COLLECTION}/documents?limit=100",
                headers=HEADERS, timeout=15
            )
            
            if resp.status_code == 200:
                docs = resp.json().get('documents', [])
                videos = []
                for d in docs:
                    videos.append({
                        'id': d['$id'],
                        'title': d.get('title', ''),
                        'url': d.get('url', ''),
                        'filename': d.get('filename', ''),
                        'description': d.get('description', ''),
                        'date': d.get('date', ''),
                        'views': d.get('views', 0),
                        'likes': d.get('likes', 0)
                    })
                return videos[::-1]
            return []
        except Exception as e:
            print(f"❌ Error: {e}")
            return []
    
    def get_video(self, video_id):
        try:
            resp = requests.get(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{VIDEOS_COLLECTION}/documents/{video_id}",
                headers=HEADERS, timeout=10
            )
            if resp.status_code == 200:
                doc = resp.json()
                return {
                    'id': doc['$id'],
                    'title': doc.get('title', ''),
                    'url': doc.get('url', ''),
                    'filename': doc.get('filename', ''),
                    'description': doc.get('description', ''),
                    'date': doc.get('date', ''),
                    'views': doc.get('views', 0),
                    'likes': doc.get('likes', 0)
                }
        except: pass
        return None
    
    def delete_video(self, video_id):
        try:
            resp = requests.delete(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{VIDEOS_COLLECTION}/documents/{video_id}",
                headers=HEADERS, timeout=10
            )
            return resp.status_code in [200, 204]
        except: return False
    
    def update_video(self, video_id, data):
        try:
            resp = requests.patch(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{VIDEOS_COLLECTION}/documents/{video_id}",
                headers=HEADERS,
                json={'data': data},
                timeout=10
            )
            return resp.status_code == 200
        except: return False
    
    def increment_views(self, video_id):
        try:
            video = self.get_video(video_id)
            if video:
                new_views = video['views'] + 1
                requests.patch(
                    f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{VIDEOS_COLLECTION}/documents/{video_id}",
                    headers=HEADERS, json={'data': {'views': new_views}}, timeout=5
                )
                return new_views
        except: pass
        return 0
    
    def increment_likes(self, video_id):
        try:
            video = self.get_video(video_id)
            if video:
                new_likes = video.get('likes', 0) + 1
                requests.patch(
                    f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{VIDEOS_COLLECTION}/documents/{video_id}",
                    headers=HEADERS, json={'data': {'likes': new_likes}}, timeout=5
                )
                return new_likes
        except: pass
        return 0
    
    def add_comment(self, video_id, user_id, username, comment):
        data = {
            'documentId': 'unique()',
            'data': {
                'video_id': video_id,
                'user_id': user_id,
                'username': username,
                'comment': comment,
                'created_at': datetime.now().strftime('%Y-%m-%d %H:%M')
            }
        }
        
        try:
            resp = requests.post(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{COMMENTS_COLLECTION}/documents",
                headers=HEADERS, json=data, timeout=10
            )
            
            if resp.status_code in [200, 201]:
                doc = resp.json()
                return {
                    'id': doc['$id'],
                    'video_id': video_id,
                    'username': username,
                    'comment': comment,
                    'created_at': datetime.now().strftime('%Y-%m-%d %H:%M')
                }
        except: pass
        return None
    
    def get_comments(self, video_id):
        try:
            resp = requests.get(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{COMMENTS_COLLECTION}/documents?limit=200",
                headers=HEADERS, timeout=10
            )
            
            if resp.status_code == 200:
                docs = resp.json().get('documents', [])
                comments = []
                for c in docs:
                    if c.get('video_id') == video_id:
                        comments.append({
                            'id': c['$id'],
                            'username': c.get('username', ''),
                            'comment': c.get('comment', ''),
                            'created_at': c.get('created_at', '')
                        })
                return comments[::-1]
        except: pass
        return []

db = SimpleDB()
print("✅ Database ready\n")

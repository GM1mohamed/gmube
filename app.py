from flask import Flask, request, jsonify, render_template, make_response
import re, os, hashlib, secrets
from datetime import datetime
from dotenv import load_dotenv
from database import db

load_dotenv()

app = Flask(__name__)

sessions = {}

def hash_password(password):
    salt = secrets.token_hex(16)
    return f"{salt}:{hashlib.sha256((password + salt).encode()).hexdigest()}"

def verify_password(password, stored):
    try:
        salt, hashed = stored.split(':')
        return hashlib.sha256((password + salt).encode()).hexdigest() == hashed
    except: return False

def upload_to_top4top(file_path):
    with open(file_path, 'rb') as f:
        resp = __import__('requests').post('https://top4top.io/index.php',
            files={'file_0_': f},
            data={'submitr': '[ رفع الملفات ]'},
            headers={'User-Agent': 'Mozilla/5.0'},
            timeout=30)
    match = re.search(r"https://[a-z0-9]+\.top4top\.io/[^\s\"'<>]+", resp.text)
    return match.group(0) if match else None

import requests as req

ENDPOINT = os.getenv('APPWRITE_ENDPOINT', 'https://cloud.appwrite.io/v1')
PROJECT_ID = os.getenv('APPWRITE_PROJECT_ID', '6a0cb7c4001f283c4dbe')
API_KEY = os.getenv('APPWRITE_API_KEY', 'standard_28a3bbea688ced4fbc172b830e307d69a8a482f5c08b3142af9917f845cb2e059b3cd6a97ea34d40ce3e1464ea3c91f4c936c61c3ca964bcea6eb8a97851ab877f70a8cbb984e99108ed37062d98b7f131e979e80e3b59b70fc67836dd67ef173b9c2f971862b976461fa125d9915408b24163aa3fa1e51c3e6374fec2223929')
HEADERS = {'X-Appwrite-Project': PROJECT_ID, 'X-Appwrite-Key': API_KEY, 'Content-Type': 'application/json'}
DATABASE_ID = 'video_platform'

def get_current_user():
    """Get user from cookie OR Authorization header"""
    token = request.cookies.get('session', '')
    if not token:
        # Try to get from Authorization header (for API calls)
        auth = request.headers.get('Authorization', '')
        if auth.startswith('Bearer '):
            token = auth[7:]
    
    return sessions.get(token)

@app.route('/')
def home():
    videos = db.get_all_videos()
    user = get_current_user()
    return render_template('home.html', videos=videos, user=user)

@app.route('/watch/<video_id>')
def watch(video_id):
    video = db.get_video(video_id)
    if not video: return '<h1 style="color:white;text-align:center;padding:100px">غير موجود</h1>'
    db.increment_views(video_id)
    user = get_current_user()
    comments = db.get_comments(video_id)
    all_videos = db.get_all_videos()
    related = [v for v in all_videos if v['id'] != video_id][:5]
    return render_template('watch.html', video=video, user=user, comments=comments, related=related)

@app.route('/explore')
def explore():
    return render_template('explore.html', videos=db.get_all_videos())

@app.route('/profile')
def profile():
    user = get_current_user()
    if not user: return '<script>alert("يجب تسجيل الدخول");window.location.href="/login"</script>'
    return render_template('profile.html', user=user, videos=db.get_all_videos())

@app.route('/upload-page')
def upload_page():
    user = get_current_user()
    if not user: return '<script>alert("يجب تسجيل الدخول");window.location.href="/login"</script>'
    return render_template('upload.html', user=user)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('register.html')
    
    data = request.get_json()
    username = data.get('username', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    if not username or not email or not password:
        return jsonify({'success': False, 'error': 'كل الحقول مطلوبة'})
    if len(password) < 6:
        return jsonify({'success': False, 'error': 'كلمة المرور قصيرة'})
    
    try:
        resp = req.get(f"{ENDPOINT}/databases/{DATABASE_ID}/collections/users/documents", headers=HEADERS, timeout=5)
        if resp.status_code == 200:
            for u in resp.json().get('documents', []):
                if u.get('email') == email: return jsonify({'success': False, 'error': 'البريد مسجل مسبقاً'})
                if u.get('username') == username: return jsonify({'success': False, 'error': 'اسم المستخدم موجود'})
    except: pass
    
    hashed = hash_password(password)
    resp = req.post(f"{ENDPOINT}/databases/{DATABASE_ID}/collections/users/documents", headers=HEADERS,
        json={'documentId': 'unique()', 'data': {'username': username, 'email': email, 'password': hashed, 'avatar': '', 'created_at': datetime.now().strftime('%Y-%m-%d %H:%M')}}, timeout=10)
    
    if resp.status_code in [200, 201]:
        return jsonify({'success': True, 'user': {'id': resp.json()['$id'], 'username': username, 'email': email}})
    return jsonify({'success': False, 'error': 'فشل التسجيل'})

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')
    
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    try:
        resp = req.get(f"{ENDPOINT}/databases/{DATABASE_ID}/collections/users/documents", headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            for u in resp.json().get('documents', []):
                if u.get('email') == email and verify_password(password, u.get('password', '')):
                    token = secrets.token_hex(32)
                    sessions[token] = {
                        'user_id': u['$id'],
                        'username': u['username'],
                        'email': u['email'],
                        'created_at': u.get('created_at', '')
                    }
                    
                    # Create response with cookie AND token in body
                    response = make_response(jsonify({
                        'success': True,
                        'token': token,
                        'user': {
                            'id': u['$id'],
                            'username': u['username'],
                            'email': u['email']
                        }
                    }))
                    
                    # Set cookie that expires in 30 days
                    response.set_cookie('session', token, httponly=True, max_age=86400*30, samesite='Lax')
                    return response
    except: pass
    
    return jsonify({'success': False, 'error': 'بيانات الدخول خاطئة'})

@app.route('/api/check-auth')
def check_auth():
    """Check if user is authenticated"""
    token = request.cookies.get('session', '') or request.headers.get('Authorization', '').replace('Bearer ', '')
    user = sessions.get(token)
    if user:
        return jsonify({'authenticated': True, 'user': user})
    return jsonify({'authenticated': False})

@app.route('/logout')
def logout():
    token = request.cookies.get('session', '')
    if token in sessions:
        del sessions[token]
    
    response = make_response('<script>localStorage.removeItem("token");localStorage.removeItem("user");window.location.href="/"</script>')
    response.delete_cookie('session')
    return response

@app.route('/upload', methods=['POST'])
def upload():
    if 'video' not in request.files:
        return jsonify({'success': False, 'error': 'لم يتم إرسال ملف'}), 400
    
    file = request.files['video']
    title = request.form.get('title', 'بدون عنوان')
    
    os.makedirs('temp_uploads', exist_ok=True)
    temp_path = os.path.join('temp_uploads', file.filename)
    file.save(temp_path)
    
    print(f"\n📤 Uploading: {file.filename}")
    url = upload_to_top4top(temp_path)
    os.remove(temp_path)
    
    if url:
        print(f"✅ URL: {url}")
        video = db.add_video(title, url, file.filename)
        if video:
            return jsonify({'success': True, 'url': url, 'video_id': video['id']})
        else:
            return jsonify({'success': False, 'error': 'Failed to save to database'}), 500
    
    return jsonify({'success': False, 'error': 'Failed to upload'}), 500

@app.route('/api/videos')
def api_videos():
    return jsonify({'success': True, 'videos': db.get_all_videos()})

@app.route('/api/video/<video_id>', methods=['PUT', 'DELETE'])
def api_video(video_id):
    if request.method == 'DELETE':
        if db.delete_video(video_id): return jsonify({'success': True})
        return jsonify({'success': False}), 500
    elif request.method == 'PUT':
        data = request.get_json()
        update_data = {}
        if 'title' in data: update_data['title'] = data['title']
        if 'description' in data: update_data['description'] = data['description']
        if db.update_video(video_id, update_data): return jsonify({'success': True})
        return jsonify({'success': False}), 500

@app.route('/api/like/<video_id>', methods=['POST'])
def api_like(video_id):
    likes = db.increment_likes(video_id)
    return jsonify({'success': True, 'likes': likes})

@app.route('/api/comment/<video_id>', methods=['POST'])
def api_comment(video_id):
    user = get_current_user()
    if not user: return jsonify({'success': False, 'error': 'يجب تسجيل الدخول'}), 401
    
    data = request.get_json()
    comment_text = data.get('comment', '').strip()
    if not comment_text: return jsonify({'success': False, 'error': 'التعليق فارغ'}), 400
    
    comment = db.add_comment(video_id, user['user_id'], user['username'], comment_text)
    if comment: return jsonify({'success': True, 'comment': comment})
    return jsonify({'success': False}), 500

if __name__ == '__main__':
    print("\n🚀 GMube شغال على http://localhost:5000\n")
    app.run(debug=True, host='0.0.0.0', port=5000)

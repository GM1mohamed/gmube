"""
نظام المصادقة - تسجيل ودخول المستخدمين
"""
import os
import requests
import hashlib
import secrets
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
USERS_COLLECTION = 'users'

# جلسات بسيطة (في الذاكرة)
sessions = {}

class Auth:
    @staticmethod
    def hash_password(password):
        """تشفير كلمة المرور"""
        salt = secrets.token_hex(16)
        hashed = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}:{hashed}"
    
    @staticmethod
    def verify_password(password, stored):
        """التحقق من كلمة المرور"""
        try:
            salt, hashed = stored.split(':')
            check = hashlib.sha256((password + salt).encode()).hexdigest()
            return check == hashed
        except:
            return False
    
    @staticmethod
    def register(username, email, password):
        """تسجيل مستخدم جديد"""
        # التحقق من وجود المستخدم
        try:
            resp = requests.get(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{USERS_COLLECTION}/documents",
                headers=HEADERS,
                timeout=5
            )
            
            if resp.status_code == 200:
                users = resp.json().get('documents', [])
                for user in users:
                    if user.get('email') == email:
                        return {'success': False, 'error': 'البريد مسجل مسبقاً'}
                    if user.get('username') == username:
                        return {'success': False, 'error': 'اسم المستخدم موجود'}
        except:
            pass
        
        # إنشاء المستخدم
        hashed_password = Auth.hash_password(password)
        
        data = {
            'documentId': 'unique()',
            'data': {
                'username': username,
                'email': email,
                'password': hashed_password,
                'avatar': '',
                'created_at': datetime.now().strftime('%Y-%m-%d %H:%M')
            }
        }
        
        try:
            resp = requests.post(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{USERS_COLLECTION}/documents",
                headers=HEADERS,
                json=data,
                timeout=10
            )
            
            if resp.status_code in [200, 201]:
                user = resp.json()
                print(f"✅ مستخدم جديد: {username}")
                return {
                    'success': True,
                    'user': {
                        'id': user['$id'],
                        'username': username,
                        'email': email,
                        'avatar': ''
                    }
                }
            else:
                return {'success': False, 'error': 'فشل التسجيل'}
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def login(email, password):
        """تسجيل الدخول"""
        try:
            resp = requests.get(
                f"{ENDPOINT}/databases/{DATABASE_ID}/collections/{USERS_COLLECTION}/documents",
                headers=HEADERS,
                timeout=10
            )
            
            if resp.status_code == 200:
                users = resp.json().get('documents', [])
                
                for user in users:
                    if user.get('email') == email:
                        if Auth.verify_password(password, user.get('password', '')):
                            # إنشاء جلسة
                            session_token = secrets.token_hex(32)
                            sessions[session_token] = {
                                'user_id': user['$id'],
                                'username': user['username'],
                                'email': user['email']
                            }
                            
                            print(f"✅ تسجيل دخول: {user['username']}")
                            return {
                                'success': True,
                                'token': session_token,
                                'user': {
                                    'id': user['$id'],
                                    'username': user['username'],
                                    'email': user['email'],
                                    'avatar': user.get('avatar', '')
                                }
                            }
                        
                return {'success': False, 'error': 'بيانات الدخول خاطئة'}
            else:
                return {'success': False, 'error': 'فشل الاتصال'}
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def get_user(token):
        """الحصول على معلومات المستخدم من الجلسة"""
        return sessions.get(token)
    
    @staticmethod
    def logout(token):
        """تسجيل الخروج"""
        if token in sessions:
            del sessions[token]
            return True
        return False

auth = Auth()

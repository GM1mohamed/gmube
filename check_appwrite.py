"""
فحص البيانات في Appwrite
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = os.getenv('APPWRITE_ENDPOINT')
PROJECT_ID = os.getenv('APPWRITE_PROJECT_ID')
API_KEY = os.getenv('APPWRITE_API_KEY')

HEADERS = {
    'X-Appwrite-Project': PROJECT_ID,
    'X-Appwrite-Key': API_KEY,
    'Content-Type': 'application/json'
}

def check_videos():
    """جلب كل الفيديوهات من Appwrite"""
    print("\n" + "="*60)
    print("🔍 فحص الفيديوهات في Appwrite")
    print("="*60 + "\n")
    
    # 1. List all videos
    url = f"{ENDPOINT}/databases/video_platform/collections/videos/documents"
    
    try:
        resp = requests.get(url, headers=HEADERS)
        
        if resp.status_code == 200:
            data = resp.json()
            total = data.get('total', 0)
            docs = data.get('documents', [])
            
            print(f"📊 إجمالي الفيديوهات: {total}\n")
            
            if docs:
                for i, doc in enumerate(docs, 1):
                    print(f"🎬 فيديو #{i}")
                    print(f"   ID: {doc['$id']}")
                    print(f"   العنوان: {doc.get('title', 'N/A')}")
                    print(f"   الرابط: {doc.get('url', 'N/A')[:60]}...")
                    print(f"   المشاهدات: {doc.get('views', 0)}")
                    print(f"   التاريخ: {doc.get('date', 'N/A')}")
                    print()
            else:
                print("❌ لا توجد فيديوهات في Appwrite!")
                print("   ارفع فيديو من الموقع أولاً")
        else:
            print(f"❌ خطأ في الاتصال: {resp.status_code}")
            print(f"   {resp.text[:200]}")
    
    except Exception as e:
        print(f"❌ فشل الاتصال: {e}")
    
    print("="*60 + "\n")

if __name__ == '__main__':
    check_videos()

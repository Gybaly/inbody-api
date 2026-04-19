from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
import uuid

from inbody_extractor import InBodyExtractor

# ✅ إنشاء التطبيق
app = FastAPI(title="InBody API", version="1.0")

# ✅ تفعيل CORS (مهم للفرونت)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # غيرها في الإنتاج
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ إنشاء extractor
extractor = InBodyExtractor()

# ✅ فولدر الصور
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# 🟢 Endpoint تجريبي
@app.get("/")
def home():
    return {
        "message": "🚀 InBody API is running",
        "status": "ok"
    }


# 🟢 Endpoint الأساسي
@app.post("/extract-inbody")
async def extract_inbody(file: UploadFile = File(...)):

    # ✅ التحقق من نوع الملف
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="الملف لازم يكون صورة")

    try:
        # 🔹 إنشاء اسم فريد للصورة
        file_ext = file.filename.split(".")[-1]
        unique_name = f"{uuid.uuid4()}.{file_ext}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_name)

        # 🔹 حفظ الصورة
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # 🔹 تشغيل الاستخراج
        result = extractor.extract_from_image(file_path)

        # 🔹 حذف الصورة بعد الاستخدام
        if os.path.exists(file_path):
            os.remove(file_path)

        # 🔴 لو فشل
        if not result:
            raise HTTPException(status_code=500, detail="فشل في استخراج البيانات")

        # 🟢 نجاح
        return {
            "status": "success",
            "data": result
        }

    except HTTPException:
        raise

    except Exception as e:
        # تأكد من حذف الصورة حتى لو حصل خطأ
        if 'file_path' in locals() and os.path.exists(file_path):
            os.remove(file_path)

        raise HTTPException(status_code=500, detail=str(e))
    

import os

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port)
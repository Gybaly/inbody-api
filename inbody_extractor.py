import google.generativeai as genai
import json
import os
import base64
import re


# ✅ قراءة API KEY من Environment Variable
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("❌ لازم تحط GEMINI_API_KEY في Environment Variables")

genai.configure(api_key=API_KEY)


class InBodyExtractor:
    def __init__(self):
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    def extract_from_image(self, image_path: str):
        if not os.path.exists(image_path):
            print(f"❌ الصورة مش موجودة: {image_path}")
            return None

        try:
            print(f"✅ الصورة: {os.path.getsize(image_path)/1024:.1f} KB")

            # 🔹 قراءة الصورة وتحويلها Base64
            with open(image_path, 'rb') as img_file:
                img_data = base64.b64encode(img_file.read()).decode()

            # 🔹 تحديد نوع الصورة
            if image_path.lower().endswith(('.jpg', '.jpeg')):
                mime_type = "image/jpeg"
            else:
                mime_type = "image/png"

            # 🔹 Prompt مضبوط
            prompt = """
            Extract structured InBody data from this image.

            Return ONLY valid JSON (no text, no explanation):

            {
              "smm": number,
              "body_fat_mass": number,
              "body_fat_percent": number,
              "visceral_fat": number,
              "bmr": number,
              "ffm": number,
              "weight": number,
              "height": number
            }

            Rules:
            - Use exact values from image
            - If missing → return -1
            - Numbers only (no units)
            """

            image_part = {
                "inline_data": {
                    "mime_type": mime_type,
                    "data": img_data
                }
            }

            # 🔥 استدعاء Gemini
            response = self.model.generate_content([prompt, image_part])
            text = response.text.strip()

            print("🤖 Gemini Raw Response:")
            print(text)

            # 🔹 تنظيف JSON
            json_text = self._extract_json(text)

            data = json.loads(json_text)

            # 🔹 تأكيد كل القيم موجودة
            data = self._normalize_data(data)

            # 🔹 حسابات إضافية
            if data["weight"] > 0:
                data["muscle_ratio"] = round((data["smm"] / data["weight"]) * 100, 2)
                data["fat_free_percent"] = round((data["ffm"] / data["weight"]) * 100, 2)
            else:
                data["muscle_ratio"] = -1
                data["fat_free_percent"] = -1

            return data

        except json.JSONDecodeError:
            print("❌ JSON parsing failed → fallback mode")
            return self._fallback_extract(text)

        except Exception as e:
            print("❌ Error:", str(e))
            return None

    # ✅ استخراج JSON من النص
    def _extract_json(self, text: str):
        start = text.find('{')
        end = text.rfind('}') + 1

        if start != -1 and end != -1:
            return text[start:end]

        raise ValueError("No JSON found in response")

    # ✅ توحيد القيم
    def _normalize_data(self, data: dict):
        keys = [
            "smm", "body_fat_mass", "body_fat_percent",
            "visceral_fat", "bmr", "ffm", "weight", "height"
        ]

        normalized = {}

        for key in keys:
            value = data.get(key, -1)

            try:
                normalized[key] = float(value)
            except:
                normalized[key] = -1

        return normalized

    # ✅ fallback لو JSON فشل
    def _fallback_extract(self, text: str):
        numbers = re.findall(r'\d+\.?\d*', text)

        if len(numbers) < 6:
            return None

        try:
            data = {
                "smm": float(numbers[0]),
                "body_fat_mass": float(numbers[1]),
                "body_fat_percent": float(numbers[2]),
                "visceral_fat": float(numbers[3]),
                "bmr": float(numbers[4]),
                "ffm": float(numbers[5]),
                "weight": float(numbers[6]) if len(numbers) > 6 else -1,
                "height": float(numbers[7]) if len(numbers) > 7 else -1,
            }

            # حسابات إضافية
            if data["weight"] > 0:
                data["muscle_ratio"] = round((data["smm"] / data["weight"]) * 100, 2)
                data["fat_free_percent"] = round((data["ffm"] / data["weight"]) * 100, 2)
            else:
                data["muscle_ratio"] = -1
                data["fat_free_percent"] = -1

            print("✅ Fallback extraction success")
            return data

        except:
            return None
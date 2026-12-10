# سرور هوش مصنوعی SmartCalc

این پروژه یک API امن برای حل سؤال ریاضی از روی عکس است. کلید OpenAI فقط روی سرور قرار می‌گیرد و به مرورگر کاربر ارسال نمی‌شود.

## امکانات
- مسیر `POST /solve` برای دریافت عکس و حل مسئله
- دو حالت `technical` (جواب کوتاه) و `procedural` (مرحله‌به‌مرحله)
- دریافت زبان پاسخ از فیلد `language`
- محدودیت حجم عکس ۱۰ مگابایت
- بررسی نوع فایل و پاسخ خطای مناسب
- مسیر `GET /health` برای بررسی روشن بودن سرور

## انتشار روی Render
1. این پوشه را در یک مخزن GitHub جداگانه یا پوشه‌ای در مخزن پروژه قرار دهید.
2. در Render گزینه **New Web Service** را انتخاب و مخزن را متصل کنید.
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. در بخش Environment متغیر `OPENAI_API_KEY` را با کلید خودتان وارد کنید. کلید را در فایل‌ها یا چت قرار ندهید.
6. `FRONTEND_ORIGINS` را برابر `https://smartcalc-app-2026.onrender.com` بگذارید.

فایل `render.yaml` همین تنظیمات پایه را مستند کرده است.

## نمونه درخواست
درخواست `multipart/form-data` به `/solve` با فیلدهای زیر:
- `image`: فایل عکس
- `mode`: `technical` یا `procedural`
- `language`: مثلاً `Persian` یا `English`

پاسخ موفق:
```json
{
  "status": "success",
  "mode": "procedural",
  "recognized_problem": "2 × 3 + 4",
  "answer": "10",
  "steps": ["ابتدا ۲ را در ۳ ضرب می‌کنیم: ۶", "سپس ۴ را اضافه می‌کنیم: ۱۰"],
  "message": ""
}
```

## نکته اتصال به صفحه فعلی
این سرور به‌تنهایی صفحه موجود SmartCalc را تغییر نمی‌دهد. بعد از انتشار، باید کد صفحه عکس در `index.html` طوری تغییر کند که عکس را با `fetch` به آدرس `/solve` بفرستد و پاسخ را نمایش دهد. این مرحله هنوز انجام نشده است.

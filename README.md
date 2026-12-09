Herr Klaus Brain & TTS Server

Herr Klausning jonli insoniy xarakteri, bosqichma-bosqich o'zgaradigan ovoz ohanglari (jahldor, odatiy, mehribon) hamda Gemini API integratsiyasi.

O'rnatish

pip install -r requirements.txt
cp .env.example .env
# .env ichiga GEMINI_API_KEY ni kiriting
uvicorn main:app --reload


Ovoz to'nlari (jahldor darajalari)

intensity=1 (jahldor_1_asabiy): rate=+8%, pitch=-2Hz, volume=+5%

intensity=2 (jahldor_2_qattiq): rate=+16%, pitch=-6Hz, volume=+18%

intensity=3 (jahldor_3_portlash): rate=+25%, pitch=-11Hz, volume=+32%

Asosiy endpointlar

POST /react — foydalanuvchi xabari yoki xatosiga javob, hissiyot holati va tayyor tts_url qaytaradi.

GET /tts?text=...&mood=jahldor&intensity=3 — ovoz ohangiga mos MP3 audio generatsiya qiladi (session_id berilsa, jahl darajasini avtomatik oladi).

GET /prompt/{session_id} — Gemini API ga to'g'ridan-to'g'ri ulanish uchun joriy system_prompt ni beradi.

GET /state/{session_id} / POST /reset/{session_id} — sessiyadagi sabr, jahl va mehr darajasini boshqarish.

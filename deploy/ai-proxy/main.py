"""
AI Proxy สำหรับ library.tfpd.go.th
รับคำถาม → สร้าง context จากกฎหมาย/ข้อสอบ → เรียก Gemini → ส่งคำตอบกลับ
"""
import asyncio, hashlib, os, json, re, time
from datetime import date
from pathlib import Path
from collections import defaultdict
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ── Config ──────────────────────────────────────────────
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_BASE    = "https://generativelanguage.googleapis.com/v1beta/models"
# ลำดับ fallback: ลองทีละ model เมื่อ 503/404
GEMINI_MODELS  = ["gemini-2.5-flash", "gemini-3.8-flash", "gemini-2.0-flash-lite"]

def _gemini_url(model: str) -> str:
    return f"{GEMINI_BASE}/{model}:generateContent?key={GEMINI_API_KEY}"
RATE_LIMIT  = int(os.environ.get("RATE_LIMIT", "50"))   # ต่อ IP ต่อวัน
RATE_WINDOW = 86400                                       # 24 ชั่วโมง

LAWS_DIR   = Path("/app/laws")
QUIZ_FILE  = Path("/app/quiz_questions.json")
DATA_DIR   = Path("/app/data")
VISITS_FILE = DATA_DIR / "visits.json"

# ── FastAPI ──────────────────────────────────────────────
app = FastAPI(title="Library AI Proxy")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://library.tfpd.go.th",
        "http://library.tfpd.go.th",
        "http://localhost:3000",
        "http://localhost:8080",
    ],
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type"],
)

# ── Rate limiting (in-memory, rolling 24h) ───────────────
_rate: dict = defaultdict(lambda: {"count": 0, "window_start": time.time()})

def check_rate(ip: str) -> int:
    """ตรวจ quota และเพิ่มตัวนับ คืนจำนวนที่เหลือ"""
    now = time.time()
    r = _rate[ip]
    if now - r["window_start"] > RATE_WINDOW:
        r["count"] = 0
        r["window_start"] = now
    if r["count"] >= RATE_LIMIT:
        raise HTTPException(429, detail=f"เกินโควต้า {RATE_LIMIT} คำถามต่อวัน กรุณารอ 24 ชั่วโมง")
    r["count"] += 1
    return RATE_LIMIT - r["count"]

def real_ip(request: Request) -> str:
    xff = request.headers.get("X-Forwarded-For") or request.headers.get("X-Real-IP")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host or "unknown"

# ── Load data at startup ─────────────────────────────────
laws_data: list[dict] = []
quiz_data: list[dict] = []

def _load_laws():
    global laws_data
    for f in sorted(LAWS_DIR.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            items = d.get("sections") or d.get("articles") or []
            unit = "ข้อ" if d.get("articles") else "มาตรา"
            laws_data.append({
                "short_name": d.get("short_name", f.stem),
                "unit": unit,
                "sections": [
                    {
                        "num": s.get("section") or s.get("article"),
                        "text": (s.get("text") or "")[:800],
                    }
                    for s in items if s.get("has_content") and s.get("text")
                ],
            })
        except Exception as e:
            print(f"[warn] load {f.name}: {e}")
    total = sum(len(l["sections"]) for l in laws_data)
    print(f"[init] loaded {len(laws_data)} laws, {total} sections")

def _load_quiz():
    global quiz_data
    try:
        quiz_data = json.loads(QUIZ_FILE.read_text(encoding="utf-8"))
        print(f"[init] loaded {len(quiz_data)} quiz questions")
    except Exception as e:
        print(f"[warn] load quiz: {e}")

_load_laws()
_load_quiz()

# ── Visitor counter ──────────────────────────────────────
_visits_lock = asyncio.Lock()

def _load_visits() -> dict:
    try:
        return json.loads(VISITS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"total": 0, "today": {"date": "", "ips": []}}

def _save_visits(v: dict):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    VISITS_FILE.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")

async def record_visit(ip: str) -> int:
    """นับ unique IP ต่อวัน คืน total ทั้งหมด"""
    ip_hash = hashlib.sha256(ip.encode()).hexdigest()[:16]
    today = date.today().isoformat()
    async with _visits_lock:
        v = _load_visits()
        if v["today"].get("date") != today:
            v["today"] = {"date": today, "ips": []}
        if ip_hash not in v["today"]["ips"]:
            v["today"]["ips"].append(ip_hash)
            v["total"] = v.get("total", 0) + 1
            _save_visits(v)
        return v["total"]

async def get_total_visits() -> int:
    async with _visits_lock:
        return _load_visits().get("total", 0)

# ── Context builder ──────────────────────────────────────
def _keywords(text: str) -> list[str]:
    return [w for w in re.findall(r"[ก-๙a-zA-Z0-9]+", text) if len(w) >= 2]

def build_context(question: str) -> str:
    words = _keywords(question)
    if not words:
        return ""

    scored: list[tuple[int, str]] = []

    # ค้นในกฎหมาย
    for law in laws_data:
        for s in law["sections"]:
            score = sum(1 for w in words if w in s["text"])
            if score > 0:
                snippet = f"[{law['short_name']} {law['unit']} {s['num']}]\n{s['text']}"
                scored.append((score, snippet))

    # ค้นในข้อสอบ (ถามตรงๆ เกี่ยวกับข้อสอบ)
    quiz_trigger = any(w in question for w in ["ข้อสอบ", "ตอบ", "ถาม", "เฉลย", "แนวข้อ"])
    if quiz_trigger:
        for q in quiz_data:
            score = sum(1 for w in words if w in (q.get("question", "") + q.get("answer", "")))
            if score > 0:
                snippet = (
                    f"[ข้อสอบ: {q.get('sectionName','')}, ตอบ {q.get('answer','')}]\n"
                    f"Q: {q.get('question','')}"
                )
                scored.append((score, snippet))

    if not scored:
        names = ", ".join(l["short_name"] for l in laws_data)
        return f"ระบบมีกฎหมายจราจร: {names}"

    scored.sort(key=lambda x: -x[0])
    return "\n\n".join(s for _, s in scored[:10])

# ── System prompt ────────────────────────────────────────
SYSTEM_PROMPT = """\
คุณเป็น "ผู้ช่วยกฎหมายจราจร" ของกองบังคับการตำรวจจราจร (บก.จร.) กองบัญชาการตำรวจนครบาล (บช.น.)

ขอบเขต:
- กฎหมายจราจรไทย (พ.ร.บ.จราจรทางบก, พ.ร.บ.รถยนต์, พ.ร.บ.ขนส่งทางบก, พ.ร.บ.ทางหลวง, กฎกระทรวง ฯลฯ)
- การปฏิบัติงานของตำรวจจราจร
- ข้อสอบและแนวคิดทางกฎหมายจราจร

กฎการตอบ:
- ตอบเป็นภาษาไทยเสมอ กระชับ ตรงประเด็น
- อ้างอิงมาตรา/ข้อกฎหมายที่เกี่ยวข้องเสมอเมื่อมี
- ถ้าไม่แน่ใจหรือข้อมูลไม่เพียงพอ ให้ระบุตรงๆ
- ไม่ตอบเรื่องนอกขอบเขตกฎหมายจราจรและตำรวจจราจร\
"""

# ── API endpoints ────────────────────────────────────────
class ChatRequest(BaseModel):
    question: str
    history: Optional[list] = []

@app.post("/api/chat")
async def chat(req: ChatRequest, request: Request):
    ip = real_ip(request)
    remaining = check_rate(ip)

    q = req.question.strip()
    if not q:
        raise HTTPException(400, detail="กรุณาพิมพ์คำถาม")
    if len(q) > 600:
        raise HTTPException(400, detail="คำถามยาวเกิน 600 ตัวอักษร")

    context = build_context(q)

    # สร้าง contents สำหรับ Gemini (multi-turn)
    # history: เฉพาะ question/answer จริง ไม่มี system prompt
    contents: list[dict] = []
    for turn in (req.history or [])[-6:]:
        role = turn.get("role")
        text = turn.get("text", "").strip()
        if role in ("user", "model") and text:
            contents.append({"role": role, "parts": [{"text": text}]})

    # คำถามปัจจุบัน + context (ไม่ต้องใส่ system prompt ซ้ำ)
    user_msg = f"คำถาม: {q}"
    if context:
        user_msg = f"--- ข้อมูลอ้างอิง ---\n{context}\n---\n\n{user_msg}"
    contents.append({"role": "user", "parts": [{"text": user_msg}]})

    # Gemini payload: system prompt อยู่ใน systemInstruction แยกต่างหาก
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": contents,
    }

    answer = None
    last_err = ""
    print(f"[chat] ip={ip} hist={len(req.history or [])} turns, q_len={len(q)}")
    async with httpx.AsyncClient(timeout=30.0) as client:
        for model in GEMINI_MODELS:
            try:
                r = await client.post(_gemini_url(model), json=payload)
                print(f"[chat] model={model} status={r.status_code}")
                if r.status_code in (503, 429):
                    last_err = f"model {model} ยุ่งอยู่ ({r.status_code})"
                    await asyncio.sleep(1)
                    continue
                if r.status_code in (403, 404):
                    print(f"[chat] {model} rejected: {r.text[:200]}")
                    last_err = f"model {model} ไม่รองรับ ({r.status_code})"
                    continue
                r.raise_for_status()
                data = r.json()
                answer = data["candidates"][0]["content"]["parts"][0]["text"]
                print(f"[chat] answered by {model}, len={len(answer)}")
                break
            except httpx.HTTPStatusError as e:
                last_err = f"model {model} ผิดพลาด ({e.response.status_code})"
                print(f"[chat] HTTPStatusError {model}: {e.response.status_code} {e.response.text[:200]}")
                continue
            except Exception as e:
                last_err = str(e)[:80]
                print(f"[chat] Exception {model}: {e}")
                break

    if answer is None:
        raise HTTPException(503, detail=f"ระบบ AI ยุ่งชั่วคราว กรุณาลองใหม่ในอีกสักครู่ ({last_err})")

    return {"answer": answer, "remaining": remaining}

@app.post("/api/visit")
async def visit(request: Request):
    ip = real_ip(request)
    total = await record_visit(ip)
    return {"total": total}

@app.get("/api/visit")
async def visit_count():
    total = await get_total_visits()
    return {"total": total}

@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "laws": len(laws_data),
        "sections": sum(len(l["sections"]) for l in laws_data),
        "quiz": len(quiz_data),
    }

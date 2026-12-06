// ============================================================
//  visitor-counter.js  —  นับผู้เข้าชมผ่าน server-side API
//  ไม่พึ่ง Firebase — ใช้ /api/visit บน library-ai container
// ============================================================

const VISIT_CACHE_KEY = "traffic_visitor_count";
const VISIT_TS_KEY    = "traffic_last_visit_ts";
const VISIT_WINDOW_MS = 24 * 60 * 60 * 1000; // 24 ชั่วโมง

// บันทึก 1 visit ต่อ browser ต่อ 24 ชั่วโมง → คืน total
export async function trackVisit() {
  const last = parseInt(localStorage.getItem(VISIT_TS_KEY) || "0", 10);
  if (Date.now() - last < VISIT_WINDOW_MS) return; // นับแล้วใน 24h
  try {
    const r = await fetch("/api/visit", { method: "POST" });
    if (r.ok) {
      const { total } = await r.json();
      localStorage.setItem(VISIT_TS_KEY, Date.now().toString());
      if (total > 0) localStorage.setItem(VISIT_CACHE_KEY, total.toString());
    }
  } catch (_) {}
}

// อ่านยอดผู้เข้าชม — แสดง cache ก่อน แล้วดึงจาก server
export async function getVisitorCount(callback) {
  const cached = localStorage.getItem(VISIT_CACHE_KEY);
  if (cached) callback(parseInt(cached, 10));
  try {
    const r = await fetch("/api/visit");
    if (r.ok) {
      const { total } = await r.json();
      localStorage.setItem(VISIT_CACHE_KEY, total.toString());
      callback(total);
    }
  } catch (_) {}
}

// Service Worker — คู่มือตำรวจจราจร
const CACHE_VER = 'traffic-police-v6';
const CACHE_STATIC = 'static-v6';
const CACHE_PDF = 'pdf-cache-v1';

const STATIC_FILES = [
  '/',
  '/index.html',
  '/logo.png',
  '/data.js',
  '/manifest.json'
];

// Offline fallback page (inline)
const OFFLINE_HTML = `<!DOCTYPE html>
<html lang="th">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ออฟไลน์ — คู่มือตำรวจจราจร</title>
<style>
  body{font-family:sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;background:#f0f4f8;color:#1a3a5c}
  .box{text-align:center;padding:40px;background:#fff;border-radius:16px;box-shadow:0 4px 24px rgba(0,0,0,.1);max-width:360px}
  h2{margin:0 0 12px;font-size:22px}p{color:#555;line-height:1.6}
  a{display:inline-block;margin-top:20px;padding:10px 24px;background:#1a3a5c;color:#fff;border-radius:8px;text-decoration:none}
</style></head>
<body><div class="box">
  <div style="font-size:48px">📡</div>
  <h2>ไม่มีสัญญาณอินเทอร์เน็ต</h2>
  <p>กรุณาตรวจสอบการเชื่อมต่อของท่าน<br>ข้อมูลที่เคยเปิดไว้จะยังใช้งานได้</p>
  <a href="/">กลับหน้าหลัก</a>
</div></body></html>`;

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE_STATIC)
      .then(c => c.addAll(STATIC_FILES))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(
        keys
          .filter(k => k !== CACHE_STATIC && k !== CACHE_PDF)
          .map(k => caches.delete(k))
      )
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const url = e.request.url;

  // ข้ามคำขอที่ไม่ใช่ GET
  if (e.request.method !== 'GET') return;

  // Network-only สำหรับ Firebase/API (ไม่ cache)
  if (url.includes('/api/') || url.includes('firestore.googleapis') ||
      url.includes('identitytoolkit') || url.includes('firebase') ||
      url.includes('securetoken')) {
    e.respondWith(fetch(e.request).catch(() => new Response('', {status: 503})));
    return;
  }

  // Cache PDF ไว้ใช้ offline (Cache-first, background update)
  if (url.includes('.pdf') || url.includes('drive.google.com/file') ||
      url.includes('docs.google.com/viewer')) {
    e.respondWith(
      caches.open(CACHE_PDF).then(async cache => {
        const cached = await cache.match(e.request);
        const fetchPromise = fetch(e.request).then(res => {
          if (res.ok) cache.put(e.request, res.clone());
          return res;
        }).catch(() => null);
        return cached || fetchPromise || new Response('PDF ไม่พร้อมใช้งาน offline', {status: 503});
      })
    );
    return;
  }

  // Static assets — Stale-while-revalidate
  e.respondWith(
    caches.open(CACHE_STATIC).then(async cache => {
      const cached = await cache.match(e.request);
      const fetchPromise = fetch(e.request).then(res => {
        if (res.ok) cache.put(e.request, res.clone());
        return res;
      }).catch(() => null);

      if (cached) {
        // อัปเดตในพื้นหลัง
        fetchPromise;
        return cached;
      }

      const networkRes = await fetchPromise;
      if (networkRes) return networkRes;

      // Offline fallback
      if (e.request.headers.get('accept')?.includes('text/html')) {
        return new Response(OFFLINE_HTML, {
          headers: {'Content-Type': 'text/html; charset=utf-8'}
        });
      }
      return new Response('', {status: 503});
    })
  );
});

// รับ message จาก page เพื่อ cache PDF ล่วงหน้า
self.addEventListener('message', async e => {
  if (e.data?.type === 'CACHE_PDF' && e.data.url) {
    try {
      const cache = await caches.open(CACHE_PDF);
      const existing = await cache.match(e.data.url);
      if (!existing) {
        const res = await fetch(e.data.url);
        if (res.ok) await cache.put(e.data.url, res);
      }
    } catch {}
  }
});

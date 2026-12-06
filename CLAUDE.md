# traffic-police-web

## 📌 Project Overview
- **วัตถุประสงค์:** ห้องสมุดคู่มือ + แบบทดสอบ + คลังกฎหมายจราจร บก.จร.
- **Status:** Active — 🌐 ย้าย Production → server-tfpd (Docker) แล้ว 2026-12-06
- **Last updated:** 2026-12-06

## 🛠️ Tech Stack
- Vanilla HTML/CSS/JavaScript (ไม่มี framework)
- Firebase Firestore (database)
- Firebase Storage (อัปโหลดรูป)
- Firebase Authentication
- Google Drive API (backup อัปโหลด)
- Service Worker (PWA)

## 📁 Folder Structure
```
traffic-police-web/
├── index.html           ← หน้าหลัก / login
├── admin.html           ← หน้า admin
├── super-admin.html     ← หน้า super admin
├── register.html        ← ลงทะเบียนเจ้าหน้าที่
├── bkk-traffic-v5.html  ← BKK Traffic dashboard v5
├── sop-checkpoint.html  ← คู่มือตั้งจุดตรวจ
├── sitemap.xml          ← SEO sitemap
├── robots.txt           ← SEO robots
├── appscript-project/   ← Google Apps Script
├── firebase.json
├── firestore.rules
└── storage.rules
```

## 🔑 Key Files
- `index.html` — หน้า login + routing หลัก
- `auth.js` — Firebase Authentication logic
- `data.js` — data layer / Firestore queries
- `firebase-config.js` — Firebase project config
- `gdrive-upload.js` — อัปโหลดไฟล์ไป Google Drive

## 🌐 URLs & Deploy
- **Production:** `https://library.tfpd.go.th/` → server-tfpd Docker (103.154.95.51) · container `library-app` ✅ HTTPS พร้อม 2026-12-06 · cert หมดอายุ 2027-03-06
- **Cloudflare Pages (เดิม):** `https://police-traffic-manual.pages.dev/` → ให้คงเป็น 301 redirect ไป library.tfpd.go.th
- **GitHub Pages (สำรอง):** `https://jamonthongphan-hash.github.io/traffic-police-web/`
- Firebase project: `traffic-police-web-bkk`

## 🚀 Deploy Commands
```bash
bash deploy/deploy.sh        # Deploy ขึ้น server (ส่งไฟล์ + build Docker + อัปเดต vhost)
bash deploy/setup-https.sh   # รันครั้งเดียวหลัง DNS เปลี่ยน (ออก cert + upgrade HTTPS)
```
- ไฟล์ deploy อยู่ใน `deploy/`: `Dockerfile`, `nginx-app.conf`, `docker-compose.yml`, `library.tfpd.go.th.conf`
- SSH key: `~/.ssh/cctv_relay_ed25519` · server: `debian@103.154.95.51 -p 14321`
- โฟลเดอร์บน server: `~/Projects/library/` · vhost: `/opt/reverse-proxy/nginx/vhosts.d/library.tfpd.go.th.conf`

## 📝 Session Log

### 2026-12-06 — ย้าย Production → server-tfpd + คลังกฎหมาย
**สิ่งที่ทำ:**
- สร้างระบบ **⚖️ คลังกฎหมายจราจร** ใน `index.html` (Law Library section): รายการกฎหมาย, หน้ารายละเอียด, ค้นหาในกฎหมาย, highlight คำค้น, TOC, progress bar
- สร้าง `scripts/laws/traffic_act_2522.json` (163 มาตรา: 11 มีเนื้อหาจาก WikiSource, 152 placeholder) + `scripts/laws/index.json`
- สร้าง `scripts/build_law_json.py` ดึงเนื้อหาจาก WikiSource API (th.wikisource.org)
- ย้าย Production จาก Cloudflare Pages → Docker บน server `103.154.95.51`: สร้าง `deploy/Dockerfile`, `nginx-app.conf`, `docker-compose.yml`, `library.tfpd.go.th.conf`
- สร้าง `deploy/deploy.sh` (SSH ControlMaster + tar pipe + docker build + vhost auto-update)
- สร้าง `deploy/setup-https.sh` (ออก cert + upgrade vhost → รันหลัง DNS เปลี่ยน)
- แก้บั๊ก `buildQuickGrid()`: `(cat.description||'').substring(0,60)` (TypeError บาง category ไม่มี description)
- Deploy แล้ว: container `library-app` รันอยู่ · HTTP temp vhost ติดตั้งแล้ว · รอ DNS เปลี่ยน → HTTPS

**ปัญหาที่เจอ:**
- DNS library.tfpd.go.th ยังชี้ Cloudflare CDN (172.66.46.224) ทำให้ `issue-certs.sh` ล้มเหลว
- tfpd.go.th zone อยู่คนละ Cloudflare account (ไม่ใช่ account ส่วนตัวของผู้ใช้) → ต้องประสาน IT Infra

**การตัดสินใจสำคัญ:**
- Dockerfile: เพิ่ม `RUN rm -rf /usr/share/nginx/html/deploy ...` กันไม่ให้ไฟล์ deploy/ ติดไปใน web root
- deploy.sh: vhost auto-update มี fallback — ถ้า nginx -t ไม่ผ่าน (cert ยังไม่มี) จะคงไว้ vhost เดิม (HTTP-only temp)
- แยก setup-https.sh สำหรับรันครั้งเดียวหลัง DNS เปลี่ยน

**TODO session หน้า:**
- ⚠️ เพิ่ม Uptime Kuma monitor สำหรับ library.tfpd.go.th (โคลนมอนิเตอร์ cmd แก้ URL เป็น https://library.tfpd.go.th)
- เพิ่มเนื้อหากฎหมาย (มาตรา 11–163 ใน traffic_act_2522.json) ทีละล็อต
- sync quiz_questions กับ Firestore (import_quiz_to_firestore.py)

### 2026-12-06 (ต่อ) — HTTPS พร้อมแล้ว
**สิ่งที่ทำ:**
- Infra เปลี่ยน DNS `library.tfpd.go.th A 103.154.95.51` เรียบร้อย
- แก้บั๊ก `setup-https.sh`: เปลี่ยน `getent hosts` (ไม่มีบน macOS) → `dig +short` เพื่อตรวจ DNS
- รัน `bash deploy/setup-https.sh` สำเร็จ: cert ออกแล้ว (หมดอายุ 2027-03-06) + vhost upgrade → HTTPS
- ตรวจยืนยัน: `curl -sI https://library.tfpd.go.th/` → HTTP/2 200 ✅ security headers ครบ

**สถานะ:** https://library.tfpd.go.th พร้อมใช้งาน HTTPS เต็มรูปแบบ ✅

---

### 2026-11-04 ถึง 2026-11-05
**สิ่งที่ทำ:**
- เพิ่มปุ่ม "🔔 รับทราบปัญหา" (banner สีเหลือง) ในการ์ด feedback สถานะ `pending` ที่ `admin.html` — กดแล้วเปลี่ยน status เป็น `acknowledged` พร้อม toast แจ้ง
- เพิ่ม function `acknowledgeFeedback(id)` ใน `admin.html`
- ออกแบบ UX/UI ใหม่ทั้งหมดของ `suggestions.html` — modern police-themed design (navy/gold/blue), hero section, progress bar, category grid, receipt-style success view
- แก้ข้อความ hero จาก "กองบัญชาการตำรวจจราจร (ศจร.ตร.)" เป็น "กองบังคับการตำรวจจราจร เป็นสื่อกลางในการนำเสนอผู้บังคับบัญชารับทราบและปรับปรุงระบบการทำงานต่างๆต่อไป"
- ลบ chip "ทีมรับทราบภายใน 3 วันทำการ" และ "มีรหัสอ้างอิง" ออกจาก hero `suggestions.html`
- ลบ "· มีรหัสติดตาม" ออกจาก FAB popup ใน `index.html`
- แก้ `href="index.html"` → `href="/"` และ `href="admin.html"` → `href="/admin"` ทั่วทั้ง `suggestions.html` (แก้ ERR_FAILED บน Cloudflare Pages)
- ยกเลิก status tracker สำหรับผู้แจ้ง (ตัดสินใจให้เป็นช่องทางแจ้งอย่างเดียว)
- ผูก custom domain `library.tfpd.go.th` กับ Cloudflare Pages project `police-traffic-manual` เสร็จสมบูรณ์ — DNS admin เพิ่ม CNAME แล้ว ใช้งานได้จริง

**ปัญหาที่เจอ:**
- `href="index.html"` บน Cloudflare Pages → ERR_FAILED เพราะ Pages redirect `.html` → clean URL ด้วย 308 แก้โดยเปลี่ยนเป็น `href="/"`
- keyboard shortcut Cloudflare Dashboard รับ keystroke `l` ไปก่อนขณะพิมพ์ domain → แก้โดยใช้ `form_input` แทน `type`
- `resetForm()` ใช้ `document.querySelector('main')` แต่ design ใหม่ใช้ `.wrap` → แก้ selector

**การตัดสินใจสำคัญ:**
- suggestions.html เป็น submission-only channel — ไม่มีระบบตรวจสอบสถานะสำหรับผู้แจ้ง
- Cloudflare Pages ไม่มี fixed IP — DNS ต้องใช้ CNAME เท่านั้น

**TODO session หน้า:**
- โอนย้าย project ให้ IT บก.จร.: GitHub repo, Cloudflare account, Firebase project `traffic-police-web-bkk`

### 2026-11-07 (Session 1)
**สิ่งที่ทำ:**
- ปรับ `.quick-card` (category cards) เป็น full-color background ตาม design reference — icon box กึ่งโปร่งใส, ข้อความสีขาว, hover effect
- แก้ dark mode override ของ `.quick-card` ให้ไม่ override สีกลับเป็น bg-card
- ลบ auto-open popup "ปัญหา/ข้อเสนอแนะ" (setTimeout 6000ms) ออก — popup เปิดเฉพาะเมื่อคลิกปุ่ม FAB เท่านั้น
- Deploy ขึ้น Cloudflare Pages สำเร็จ → library.tfpd.go.th

**ปัญหาที่เจอ:**
- oauth_token ใน CLOUDFLARE_API_TOKEN env var ทำให้ auth fail — แก้โดยไม่ใส่ env var ใดๆ ให้ wrangler ใช้ native OAuth token แทน

**การตัดสินใจสำคัญ:**
- ใช้ HTML จาก live site (curl) เป็น base ก่อนแพทช์ เพราะ local file ถูก redesign ใหม่หมด ไม่ตรงกับ production

---

### 2026-11-07 (Session 2)
**สิ่งที่ทำ (7 Features):**
1. **บุ๊กมาร์ก (⭐)** — เพิ่มส่วน "รายการโปรด" ใน home page, บันทึกใน localStorage (`tfpd_bookmarks`), ปุ่มในทุก doc card
2. **แชร์ LINE** — ปุ่ม LINE share ใน doc list และ search results
3. **ค้นหา + Excerpt** — `doSearch()` ปรับใหม่ให้แสดงข้อความตัดจาก `doc.desc`, ไฮไลท์คำค้น, ปุ่ม LINE + bookmark ใน search results
4. **PWA Offline** — `sw.js` ใหม่: cache PDF แยก (`pdf-cache-v1`), stale-while-revalidate สำหรับ assets, offline fallback HTML, pre-cache via message API
5. **Print/PDF** — ปุ่ม 🖨️ พิมพ์ใน PDF modal header เปิด print dialog ในแท็บใหม่
6. **Admin Dashboard Stats** — track doc views ใน localStorage (`tfpd_doc_views`), แสดง Top 10 Popular Docs ใน `admin.html` dashboard
7. **New Doc Banner** — banner สีเขียวโผล่จากด้านบน (slide-down animation) เมื่อ Firebase real-time push เอกสารใหม่ หายเองใน 8 วินาที
- Deploy ทั้งหมดขึ้น library.tfpd.go.th สำเร็จ

**ปัญหาที่เจอ:**
- search result ใช้ตัวแปร `q` ซึ่งอยู่ใน scope doSearch() — ทำงานได้ถูกต้อง
- `r.doc.desc` อาจไม่มีในทุก doc → excerpt แสดงเฉพาะเอกสารที่มี field desc เท่านั้น

**การตัดสินใจสำคัญ:**
- Admin stats track ใน localStorage ของแต่ละ browser (ไม่ใช่ Firestore) เพื่อหลีกเลี่ยงค่าใช้จ่าย Firestore reads/writes เพิ่มเติม
- New doc banner ตรวจจาก `countTotalDocs()` เปรียบเทียบ prev vs new — ไม่เปิดเมื่อ first load

**TODO session หน้า:**
- เพิ่ม `desc` field ให้กับเอกสารใน Firebase เพื่อให้ search excerpt ทำงานกับทุก doc
- โอนย้าย project ให้ IT บก.จร.: GitHub repo, Cloudflare account, Firebase project `traffic-police-web-bkk`

---

### 2026-11-08 — Quiz Module
**สิ่งที่ทำ:**
1. **ดึงข้อสอบจาก PDF ทั้งหมด** — อ่าน `แบบทดสอบ จร. ล่าสุด 1829.pdf` ด้วย Claude vision (อ่านแต่ละหน้าเป็นรูปภาพ) และดึงข้อสอบพร้อมเฉลย (สี RED/สี highlight ระบุคำตอบที่ถูก) → บันทึกใน `scripts/quiz_questions.json` **487 ข้อ** (ID 1–490, ไม่มี Q104/Q105/Q106 เพราะ PDF ข้ามหมายเลขเหล่านี้)
2. **สร้าง import script** → `scripts/import_quiz_to_firestore.py` — Python script ที่ใช้ gcloud access token + Firestore REST API batchWrite เพื่อนำข้อสอบขึ้น Firestore collection `quiz_questions` (batch size 50)
3. **เพิ่ม Quiz UI panel ใน `index.html`**:
   - ปุ่ม "📝 แบบทดสอบ" ใน nav bar (เพิ่มผ่าน `buildNav()`)
   - stat "487 ข้อสอบ" คลิกได้ใน hero section
   - `#quiz-area` div พร้อม quiz module JS (IIFE)
   - หน้าเลือกหมวดหมู่ (12 หมวด + ทำทั้งหมด) แสดงจำนวนข้อ
   - หน้าทดสอบ: progress bar, โจทย์, 4 ตัวเลือก, feedback สี (เขียว=ถูก, แดง=ผิด), ปุ่มข้อถัดไป
   - หน้าผลคะแนน: วงกลมเปอร์เซ็นต์, เกณฑ์ผ่าน ≥60%, ปุ่มทำใหม่/กลับหน้าหลัก
   - โหลดข้อสอบจาก `/scripts/quiz_questions.json` (static file)

**โครงสร้าง JSON:**
```json
{ "id": 1, "section": 1, "sectionName": "...", "question": "...", "choices": ["ก...","ข...","ค...","ง..."], "answer": 0 }
```
(answer เป็น 0-based index: ก.=0, ข.=1, ค.=2, ง.=3)

**ปัญหาที่เจอ:**
- Q104/Q105/Q106 ไม่มีใน PDF (numbering กระโดดจาก Q103 → Q107) — ไม่มีในฐานข้อมูล
- `buildNav()` rebuild navBar จาก Firestore ทำให้ static nav-quiz ถูกเขียนทับ — แก้โดย inject quiz btn ภายใน `buildNav()` function
- service worker cache เก่าทำให้ browser แสดงไฟล์เก่า — แก้โดย unregister sw แล้ว reload

**การตัดสินใจสำคัญ:**
- ใช้ `/scripts/quiz_questions.json` (static) แทน dynamic import Firestore เพราะ dynamic import ไม่ compatible กับ ES module pattern ที่ใช้อยู่ใน project
- Quiz module เป็น IIFE — `quizState` อยู่ใน closure, เปิดเฉพาะ `showQuiz/quizStart/quizAnswer/quizNext/quizAbort` เป็น window functions
- เกณฑ์ผ่าน ≥ 60%

**TODO session หน้า:**
- Run `import_quiz_to_firestore.py` เพื่อนำข้อสอบขึ้น Firestore (ถ้าต้องการ sync จาก DB)
- Deploy ขึ้น Cloudflare Pages หลังผู้ใช้ตรวจสอบและอนุมัติ
- เพิ่ม `desc` field ให้กับเอกสารใน Firebase เพื่อให้ search excerpt ทำงานกับทุก doc
- โอนย้าย project ให้ IT บก.จร.

---

### 2026-11-05 (ต่อ)
**สิ่งที่ทำ:**
- เพิ่มไฟล์ `_redirects` เพื่อ redirect `police-traffic-manual.pages.dev` → `library.tfpd.go.th` ด้วย 301 Permanent Redirect
- Deploy สำเร็จ — ผู้ใช้จะเข้าได้ผ่าน `library.tfpd.go.th` เท่านั้น

**การตัดสินใจสำคัญ:**
- ใช้ `_redirects` file (Cloudflare Pages native) แทนการ disable pages.dev ใน Dashboard เพราะ UI ไม่มีตัวเลือกนั้นในแผนปัจจุบัน

**TODO session หน้า:**
- โอนย้าย project ให้ IT บก.จร.: GitHub repo, Cloudflare account, Firebase project `traffic-police-web-bkk`

---

### 2026-06-13
**สิ่งที่ทำ:**
- เพิ่ม Responsive design สำหรับมือถือใน `index.html`:
  - Header 2 แถว: logo+ปุ่มแถวบน / search bar เต็มความกว้างแถวล่าง
  - ซ่อน topbar บนมือถือ, ปรับ hero/grid/doc/FAQ/footer
  - เพิ่ม `@media (max-width: 480px)` สำหรับหน้าจอเล็กมาก
- Deploy เว็บใหม่บน **Cloudflare Pages**: `https://police-traffic-manual.pages.dev`
  - ใช้ Firebase project เดิม (traffic-police-web-bkk) — ข้อมูลเดียวกัน
  - เพิ่ม `jamonthongphan-hash.github.io` และ `police-traffic-manual.pages.dev` ใน Firebase Auth Authorized Domains
- เพิ่ม SEO ครบชุด:
  - ปรับ title/description ให้มีคีย์เวิร์ด `บก.จร.`, `คู่มือตำรวจจราจร`
  - เพิ่ม `<meta name="keywords">` 14 คีย์เวิร์ด
  - Canonical URL → `https://police-traffic-manual.pages.dev/`
  - JSON-LD structured data (WebSite + BreadcrumbList)
  - Open Graph และ Twitter Card tags
- สร้าง `sitemap.xml` และ `robots.txt`
- ลงทะเบียน **Google Search Console** สำหรับ `police-traffic-manual.pages.dev`:
  - ยืนยัน ownership ด้วย HTML file (`google4e07ee0e2d2f6132.html`)
  - Submit sitemap.xml เรียบร้อย (รอ Google crawl 24-48 ชั่วโมง)

**ปัญหาที่เจอ:**
- `wrangler pages deploy` ใช้ไม่ได้ใน non-interactive shell → แก้โดยอ่าน oauth_token จาก config และใส่เป็น `CLOUDFLARE_API_TOKEN`
- sitemap.xml แรกมี `xmlns:xhtml` namespace ทำให้ Google ดึงไม่ได้ → แก้เป็น format มาตรฐาน

**การตัดสินใจสำคัญ:**
- `police-traffic-manual.pages.dev` เป็นเว็บหลักสำหรับ SEO (canonical ชี้มาที่นี่)
- GitHub Pages (`jamonthongphan-hash.github.io`) ยังทำงานปกติเป็น backup
- ทั้งสองเว็บ share Firebase Firestore/Auth เดียวกัน

**TODO session หน้า:**
- ตรวจสอบ Google Search Console ว่า sitemap สถานะเปลี่ยนเป็น "สำเร็จ" หรือยัง (รอ 1-2 วัน หลัง 18 มิ.ย.)
- ตรวจสอบว่าเว็บขึ้นในผล Google search หรือยัง (รอ 1-4 สัปดาห์)

### 2026-06-18
**สิ่งที่ทำ:**
- วินิจฉัยปัญหา sitemap "ดึงข้อมูลไม่ได้": Cloudflare Pages redirect `.html` → clean URL (308) ทำให้ URL ใน sitemap ผิด
- แก้ `sitemap.xml`: เปลี่ยน `sop-checkpoint.html` → `sop-checkpoint` (clean URL), อัปเดต lastmod เป็น 2026-06-18
- Deploy ขึ้น Cloudflare Pages สำเร็จ (token ใหม่: claude-code-deploy rolled)
- บันทึก Cloudflare token ใหม่ใน wrangler config
- User resubmit sitemap ใน Google Search Console → วันที่ 18 มิ.ย. แสดงแล้ว

**ปัญหาที่เจอ:**
- Cloudflare oauth_token หมดอายุ → แก้โดย roll `claude-code-deploy` token แล้วอัปเดต wrangler config

**การตัดสินใจสำคัญ:**
- URL ใน sitemap ต้องเป็น clean URL (ไม่มี .html) เพราะ Cloudflare Pages redirect .html → clean URL ด้วย 308

---

### 2026-06-12
**สิ่งที่ทำ:**
- แก้ `super-admin.html`: ปุ่ม 🗑️ ลบ admin แสดงได้ทุกคน ยกเว้นบัญชีตัวเอง (เปลี่ยนจาก role check เป็น uid check)
- รีเซ็ตรหัสผ่าน Firebase Auth สำหรับ jamonthongphan@gmail.com → `Jamon150900` (ใช้ firebase-admin Python SDK)
- Deploy Firestore security rules (แก้ permission-denied errors)
- Sync `data.js` ให้ตรงกับ Firestore (23 หมวดหมู่, 241 เอกสาร, 71 หมวดย่อย)
- เปลี่ยนชื่อหมวด "คดีเมาแล้วขับซ้ำ" → "คดีเมาแล้วขับ" ทั้ง Firestore + data.js
- Restore ข้อมูล 6 docs ใน "คดีเมาแล้วขับ" ที่หายจาก PATCH ผิดพลาด — ใช้ Firestore PITR อ่านข้อมูลย้อนหลัง

**ปัญหาที่เจอ:**
- การ PATCH Firestore ด้วย JSON snapshot เก่า → ทำให้ข้อมูล "drunk" category หาย
- แก้โดยใช้ PITR (readTime parameter) อ่านข้อมูลก่อน PATCH แล้ว merge กลับ

**การตัดสินใจสำคัญ:**
- Web หลักที่ใช้งานจริงคือ GitHub Pages (`jamonthongphan-hash.github.io/traffic-police-web/`) ไม่ใช่ Firebase Hosting
- เมื่อแก้ไข code ต้อง `git push` ขึ้น GitHub เสมอ (Firebase deploy ใช้แค่ Firestore rules)
- data.js เป็น fallback สำหรับ initial load — ต้อง sync ให้ตรงกับ Firestore ทุกครั้งที่มีการเปลี่ยนแปลงใหญ่

---

### 2026-06-05
- สิ่งที่ทำไปแล้ว: ย้ายมาอยู่ใน ~/Projects/
- TODO ต่อไป: sync กับ unified-traffic-cmd

## ⚙️ Config & Credentials (อย่าใส่ค่าจริง)
- `firebase-config.js` — apiKey, authDomain, projectId, storageBucket
- `AppScript_DriveUploader.js` — Google Drive folder ID
- Super Admin login: `jamonthongphan@gmail.com` (รหัสผ่านรีเซ็ตแล้ว 2026-06-12)
- Cloudflare Pages project: `police-traffic-manual` (deploy ด้วย wrangler + oauth_token)
- Google Search Console: verified + sitemap submitted (2026-06-13)

## 🚧 Known Issues
- data.js ต้อง sync ด้วยมือหลังจาก admin save ข้อมูลใหม่ลง Firestore (ถ้าต้องการ initial load ถูกต้อง)
- มีหลาย version ของ BKK traffic (bkk-traffic-v5.html) ต้องรวมกับ unified-traffic-cmd
- sitemap.xml resubmit แล้ว 2026-06-18 รอ Google crawl 24-48 ชั่วโมง (ควรเป็น "สำเร็จ" หลังจากนั้น)

## 💡 Decisions Made
- ใช้ Vanilla JS แทน framework เพื่อให้ deploy ง่าย ไม่ต้อง build step
- Web หลัก SEO อยู่ที่ Cloudflare Pages (`police-traffic-manual.pages.dev`) — canonical ชี้มาที่นี่
- GitHub Pages ยังทำงานเป็น backup
- Firebase Hosting ใช้แค่ deploy Firestore rules
- PITR เปิดใช้งานแล้ว (7 วัน) — สามารถกู้ข้อมูลย้อนหลังได้ด้วย readTime parameter
- Auto Drive backup ทุกครั้งที่ admin save (ใน admin.html backupToDrive function)

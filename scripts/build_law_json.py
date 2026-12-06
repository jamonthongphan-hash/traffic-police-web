#!/usr/bin/env python3
"""
สร้าง traffic_act_2522.json จาก WikiSource + โครงสร้างครบ
"""
import json, re, ssl, urllib.request, urllib.parse, os

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
WIKI_API = "https://th.wikisource.org/w/api.php"

THAI_NUM = {'๐':'0','๑':'1','๒':'2','๓':'3','๔':'4','๕':'5','๖':'6','๗':'7','๘':'8','๙':'9'}
def thai2arab(s): return ''.join(THAI_NUM.get(c,c) for c in s)

def fetch_wiki(title):
    p = urllib.parse.urlencode({'action':'query','titles':title,'prop':'revisions',
                                 'rvprop':'content','rvslots':'main','format':'json'})
    req = urllib.request.Request(f"{WIKI_API}?{p}", headers={"User-Agent":"tfpd-bot/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
        d = json.loads(r.read().decode())
    for _, page in d['query']['pages'].items():
        rv = page.get('revisions', [])
        if rv:
            return rv[0].get('slots',{}).get('main',{}).get('*','')
    return ''

def clean(text):
    text = re.sub(r"'{2,}", '', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\{\{[^}]*\}\}', '', text)
    text = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]+)\]\]', r'\1', text)
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def parse_sections(wikitext, start_section=1):
    sections = []
    pat = re.compile(r'(?:^|\n)\s*มาตรา\s*([๐-๙\d]+(?:\s*ทวิ|\s*ตรี|\s*จัตวา)?)\s*', re.MULTILINE)
    matches = list(pat.finditer(wikitext))
    for i, m in enumerate(matches):
        raw_num = m.group(1).strip()
        arab = thai2arab(raw_num)
        try: num = int(arab)
        except: num = raw_num
        body_start = m.end()
        body_end = matches[i+1].start() if i+1 < len(matches) else len(wikitext)
        body = clean(wikitext[body_start:body_end]).strip()
        if body:
            sections.append({"section": num, "section_thai": raw_num, "text": body})
    return sections

print("📥 ดึงข้อมูลจาก WikiSource...")
t_preamble = fetch_wiki("พระราชบัญญัติจราจรทางบก พ.ศ. ๒๕๒๒/อารัมภบท")
t_chap1    = fetch_wiki("พระราชบัญญัติจราจรทางบก พ.ศ. ๒๕๒๒/หมวด ๑")

sections_wiki = []
sections_wiki += parse_sections(t_preamble)
sections_wiki += parse_sections(t_chap1)
print(f"  ✅ จาก WikiSource: {len(sections_wiki)} มาตรา")

# โครงสร้างหมวดหมู่ทั้งหมด พ.ร.บ.จราจรทางบก (163 มาตรา)
STRUCTURE = [
    # (หมวดหลัก, หมวดย่อย, range)
    ("ทั่วไป", None, range(1, 6)),
    ("ลักษณะ ๑ การใช้รถ", "หมวด ๑ ลักษณะของรถที่ใช้ในทาง", range(6, 11)),
    ("ลักษณะ ๑ การใช้รถ", "หมวด ๒ การใช้ไฟหรือเสียงสัญญาณของรถ", range(11, 18)),
    ("ลักษณะ ๑ การใช้รถ", "หมวด ๓ การบรรทุก", range(18, 21)),
    ("ลักษณะ ๒ สัญญาณจราจรและเครื่องหมายจราจร", None, range(21, 31)),
    ("ลักษณะ ๓ การใช้ทางเดินรถ", "หมวด ๑ การขับรถ", range(31, 44)),
    ("ลักษณะ ๓ การใช้ทางเดินรถ", "หมวด ๒ การขับแซงและผ่านขึ้นหน้า", range(44, 50)),
    ("ลักษณะ ๓ การใช้ทางเดินรถ", "หมวด ๓ การออกรถ การเลี้ยวรถและการกลับรถ", range(50, 59)),
    ("ลักษณะ ๓ การใช้ทางเดินรถ", "หมวด ๔ การหยุดรถและการจอดรถ", range(59, 72)),
    ("ลักษณะ ๔ หน้าที่ผู้ขับขี่ต่อคนเดินเท้า", None, range(72, 79)),
    ("ลักษณะ ๕ ความเร็วและระยะห่าง", None, range(79, 85)),
    ("ลักษณะ ๖ ทางร่วมทางแยก", None, range(85, 92)),
    ("ลักษณะ ๗ รถใช้สิทธิพิเศษ", None, range(92, 101)),
    ("ลักษณะ ๘ อุบัติเหตุ", None, range(101, 102)),
    ("ลักษณะ ๙ การทดสอบสมรรถภาพผู้ขับขี่", None, range(102, 104)),
    ("ลักษณะ ๑๐ เจ้าพนักงานจราจร", None, range(104, 110)),
    ("ลักษณะ ๑๑ ใบสั่ง", None, range(110, 115)),
    ("ลักษณะ ๑๒ ค่าปรับ", None, range(115, 120)),
    ("ลักษณะ ๑๓ บทกำหนดโทษ", None, range(120, 158)),
    ("บทเฉพาะกาล", None, range(158, 164)),
]

# สร้าง map section → header
section_headers = {}
for laksana, mawad, r in STRUCTURE:
    for n in r:
        section_headers[n] = {"laksana": laksana, "mawad": mawad or ""}

# merge WikiSource กับ placeholder
wiki_map = {s["section"]: s for s in sections_wiki}

all_sections = []
for n in range(1, 164):
    hdr = section_headers.get(n, {"laksana": "", "mawad": ""})
    if n in wiki_map:
        s = dict(wiki_map[n])
        s["laksana"] = hdr["laksana"]
        s["mawad"] = hdr["mawad"]
        s["has_content"] = True
        all_sections.append(s)
    else:
        # placeholder
        all_sections.append({
            "section": n,
            "section_thai": f"มาตรา {n}",
            "laksana": hdr["laksana"],
            "mawad": hdr["mawad"],
            "text": "",
            "has_content": False,
        })

law = {
    "id": "traffic_act_2522",
    "name": "พระราชบัญญัติจราจรทางบก พ.ศ. 2522",
    "short_name": "พ.ร.บ.จราจรทางบก",
    "category": "กฎหมายหลัก",
    "tags": ["จราจร", "ขับขี่", "บทลงโทษ", "ตำรวจจราจร"],
    "source": "WikiSource (th.wikisource.org)",
    "source_url": "https://th.wikisource.org/wiki/พระราชบัญญัติจราจรทางบก_พ.ศ._2522",
    "note": "เนื้อหามาตรา 1–10 จาก WikiSource · มาตราอื่นอยู่ระหว่างเพิ่มเติม",
    "section_count": len(all_sections),
    "content_count": len(wiki_map),
    "structure": [
        {"laksana": lk, "mawad": mw or "", "range": [list(r)[0], list(r)[-1]]}
        for lk, mw, r in STRUCTURE
    ],
    "sections": all_sections,
}

out = "scripts/laws/traffic_act_2522.json"
os.makedirs("scripts/laws", exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    json.dump(law, f, ensure_ascii=False, indent=2)

print(f"\n✅ บันทึก {out}")
print(f"   {len(all_sections)} มาตรา  ({len(wiki_map)} มีเนื้อหา, {len(all_sections)-len(wiki_map)} placeholder)")


import json,glob,pymupdf as fitz, re
O=sorted(glob.glob(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10\out\WWW_I_canonical_CANDIDATE_*"))[-1]
pf=json.load(open(O+r"\PREFLIGHT.json",encoding="utf-8"))
for g in ("disclaimer_drafting_notes","production_artifacts"):
    v=pf["checks"][g]; print(g, v["result"], v.get("hit_total"))
    seen=set()
    for h in v.get("hits",[]):
        key=(h.get("rule"),h.get("match"),h.get("layer") or h.get("where") or h.get("doc"))
        if key in seen: continue
        seen.add(key); print("   ", json.dumps({k:h.get(k) for k in ("rule","match","layer","where","doc","file","context") if h.get(k)},ensure_ascii=False)[:300])
pdf=glob.glob(O+r"\*_INTERIOR_6x9.pdf"); pdf=[p for p in pdf if "TRACEABILITY" not in p][0]
d=fitz.open(pdf); words=sum(len(d[i].get_text("text").split()) for i in range(d.page_count))
print("rendered pages",d.page_count,"words in PDF text",words)
print(repr(d[10].get_text("text")[:300]))
fs=[]
for f in d.get_page_fonts(10, full=True): fs.append(f[3])
print(fs)

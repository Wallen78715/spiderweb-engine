#!/usr/bin/env python3
"""EPUBCheck on REAL EPUBs (read-only), using the sister seat's portable tools IN PLACE (nothing installed, nothing copied into the system):
  java  = ...\\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\\_work\\tools\\jdk-21.0.13.1+2-jre\\bin\\java.exe
  jar   = ...\\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\\_work\\tools\\epubcheck-5.2.1\\epubcheck.jar
The JRE's bin folder is put first on PATH for THIS process and its children only. For every EPUB: (1) the publish pipeline's own gate
function epubcheck(jar, epub) from v1.8.2 (the function behind both gates `epubcheck` and `epubcheck_traceability`), (2) EPUBCheck's own JSON
report (message ids + severities), (3) spiderweb_package.py check_epub (line 518-519: declared cover). The tools are hashed before and after.
Run under C:\\Python315 (PyMuPDF for spiderweb). Output: dead_gates_evidence/epubcheck_real/ (new folder)."""
import glob, hashlib, importlib.util, json, os, subprocess, sys
from pathlib import Path

ENG = Path(r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10")
TOOLS = Path(r"C:\Users\user\Downloads\_BOOK_PRODUCTION_2026-12-10\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\_work\tools")
JRE = TOOLS / "jdk-21.0.13.1+2-jre"; JAVA = JRE / "bin" / "java.exe"; JAR = TOOLS / "epubcheck-5.2.1" / "epubcheck.jar"
OUT = ENG / "dead_gates_evidence" / (sys.argv[1] if len(sys.argv) > 1 else "epubcheck_real"); OUT.mkdir(parents=True, exist_ok=False)   # a new folder per run
os.environ["PATH"] = str(JRE / "bin") + os.pathsep + os.environ.get("PATH", "")


def sha(p):
    p = os.path.abspath(str(p))
    if os.name == "nt" and not p.startswith(r"\\?" + "\\"):
        p = r"\\?" + "\\" + p   # long paths (the A4 package EPUBs exceed MAX_PATH)
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tree_hash(root):
    h = hashlib.sha256(); n = 0
    for p in sorted(Path(root).rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest()); n += 1
    return h.hexdigest(), n


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


before = {"java_exe": sha(JAVA), "epubcheck_jar": sha(JAR), "tools_tree": tree_hash(TOOLS)}
P = load("pp182", ENG / "engine" / "publish_pipeline_v1.8.2_livegates.py"); SW = load("swp", ENG / "engine" / "spiderweb_package.py"); C = SW.load_canonical()
import shutil
ver = {"java_on_path_resolves_to": shutil.which("java"),
       "java_version": subprocess.run([str(JAVA), "-version"], capture_output=True, text=True).stderr.strip().splitlines(),
       "epubcheck_version": subprocess.run([str(JAVA), "-jar", str(JAR), "--version"], capture_output=True, text=True).stdout.strip().splitlines()}
dev = Path(r"C:\Users\user\AppData\Local\hermes\cache\scratch\dg_probe\dev_e2e_1\B_PASS")
cases = [("AMC III upload EPUB (Desktop copy; EPUBCheck 0/0/0 on 8 Nov per the package)", Path(r"C:\Users\user\Desktop\AMC_B12_v0.9.13_KINDLE_EPUB_R3.epub")),
         ("WWW_I r15 Kindle EPUB (KDP upload set)", Path(r"C:\Users\user\Downloads\_BOOK_PRODUCTION_2026-12-10\WWW_I_r15_KDP_UPLOAD_SET\WWW_I_KINDLE_FINAL.epub")),
         ("WWW_I r12 Kindle EPUB (phone-mirror copy)", ENG / "inputs" / "WWW_I_phone_mirror" / "WWW_I_KINDLE_MANUSCRIPT.epub")]
cases += [(f"publish pipeline v1.8.2 build B_PASS: {Path(p).name[-40:]}", Path(p)) for p in sorted(glob.glob(str(dev / "**" / "*.epub"), recursive=True))]
cases += [(f"A4 package (v1.8 build): {Path(p).parent.name[:40]}", Path(p)) for p in sorted(glob.glob(str(ENG / "L/scratchpad/SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/packages/*/*.epub")))[:4]]
rows = []
for i, (label, epub) in enumerate(cases):
    g = P.epubcheck(str(JAR), str(epub))                      # the pipeline's own gate function (v1.8.2 == v1.8.1 here)
    jout = OUT / f"epubcheck_{i:02d}.json"
    subprocess.run([str(JAVA), "-jar", str(JAR), str(epub), "--json", str(jout)], capture_output=True, text=True, timeout=600)
    msgs = json.loads(jout.read_text(encoding="utf-8")).get("messages", []) if jout.exists() else []
    ids = sorted({f"{m.get('severity')}:{m.get('ID')}" for m in msgs})
    ce, _t = SW.check_epub(str(epub), C, None, None)
    rows.append({"case": label, "file": str(epub), "sha256": sha(epub), "pipeline_gate_epubcheck": g, "epubcheck_message_ids": ids, "epubcheck_json": str(jout),
                 "spiderweb_epub_structure": ce["epub_structure"]["result"], "spiderweb_declared_cover": not any("no cover image declared" in x for x in ce["epub_structure"].get("problems", [])),
                 "spiderweb_problems": ce["epub_structure"].get("problems", [])})
    print(f"{label[:70]:70} gate={g['result']:11} f/e/w/i={g.get('fatals')}/{g.get('errors')}/{g.get('warnings')}/{g.get('infos')}  ids={ids[:4]}  spiderweb={rows[-1]['spiderweb_epub_structure']} cover_declared={rows[-1]['spiderweb_declared_cover']}", flush=True)
after = {"java_exe": sha(JAVA), "epubcheck_jar": sha(JAR), "tools_tree": tree_hash(TOOLS)}
doc = {"tools": {"java": str(JAVA), "jar": str(JAR)}, "versions": ver, "tools_before": before, "tools_after": after, "tools_unchanged": before == after, "rows": rows}
(OUT / "EPUBCHECK_REAL_EPUBS.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")
print("versions:", json.dumps(ver)); print("tools unchanged by the runs:", before == after, before["tools_tree"])

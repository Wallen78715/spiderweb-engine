# 00 — DEAD GATES FIXED · publish pipeline v1.8.2 · 10–11 Dec 2026

## Bottom line

- **The three print gates can now fail.** `trim_size`, `single_pages_no_bleed` and `cover_geometry` are live in a NEW file, `engine/publish_pipeline_v1.8.2_livegates.py`, with sha256 `977c5173d5f3dca960bc3f793d92eda953173e9dd304b711850d39602f14a02a`.
  - v1.8.1 is untouched (`1b47b7b6…572c88`), because `spiderweb_package.py` pins it by hash.
- **Control arm, before and after.** Both runs had a verified-green unmutated baseline first.
  - v1.8.1 (CA_RUN_002): **BITES 30 / PARTIAL 0 / DEAD_CONTROL 3 / NOT_EXECUTED 2**. Baseline 39/39.
  - v1.8.2 (CA_RUN_003): **BITES 33 / PARTIAL 0 / DEAD_CONTROL 0 / NOT_EXECUTED 2**. Baseline 45/45 tests, 988 assertions. This is exactly the tally predicted before the run.
- **Determinism.** CA_RUN_003 and CA_RUN_004 were run against the same pinned subject hash. Result: see §3.3.
- **Java.** Worth installing as a portable JRE plus the EPUBCheck 5.2.1 jar. The main reason is that spiderweb.cmd can never mark Kindle READY without it. It would NOT catch a missing EPUB cover; spiderweb_package.py line 518 does that.
- **For a real book, Johan runs `spiderweb.cmd`** (spiderweb_package.py v1.1). He should never use publish_pipeline v1.8.1 for anything that will be printed.

## 1. Root cause: Johan's hypothesis, tested

Johan's hypothesis was: *"each dead gate compares a value against itself."* It is **partly right: true for one gate, not for the other two.** All three were blind, for three different reasons.

| Gate (v1.8.1) | The comparison, quoted | EXPECTED comes from | ACTUAL comes from | Independent? |
|---|---|---|---|---|
| `trim_size`, line 1117 | `"PASS" if sizes and all(abs(w - 432) < 1 and abs(h - 648) < 1 for w, h in sizes) else "FAIL"` | the literal 432 × 648 pt written in the gate line | `sizes`, from `pdf_pages()` at line 238: the MediaBox of `r.pages[:3]`, i.e. **the first 3 pages only** | The value is independent (a constant). But the renderer hard-codes the same 6 × 9 (line 302, `@page {{ size: 6in 9in; …`), no input can declare a trim, and pages 4 to N are never read. |
| `single_pages_no_bleed`, line 1147 | `{"result": "PASS", "detail": "one page per PDF page at trim size; no bleed (no bleeding images)"}` | none | none: nothing is measured | No comparison exists. It is a hard-coded PASS, a self-attestation rather than a self-comparison. |
| `cover_geometry`, lines 1151–1155 | Line 1151 computes `width` and `height`. Line 1152 renders the cover at that size. Line 1155: `"PASS" if cp == 1 and abs(csz[0][0] - width * 72) < 1 and abs(csz[0][1] - height * 72) < 1` | `width` and `height`, the same variables handed to the renderer one line earlier | the MediaBox of the cover just rendered from those variables | **No. This is exactly Johan's mechanism.** A wrong page count, spine factor or paper moves both sides at once. Only the `cp == 1` page-count clause is live. |

**Measured, not argued: a renderer-drift probe.** I changed ONLY the renderer, never the assertion, in throw-away copies of each engine. I then built the same synthetic book through each copy's real command line. Script: `control_arm/renderer_drift_probe.py`. Results: `dead_gates_evidence/renderer_drift/RENDERER_DRIFT_RESULTS.json`. A gate that does not move when the output is wrong has no independent reference. Each cell reads trim / single pages / cover.

| Drift | v1.8.1 | v1.8.2 |
|---|---|---|
| RD0 none (control) | PASS / PASS / PASS | PASS / PASS / PASS |
| RD1 cover renderer handed 40 pages too many | PASS / PASS / **PASS** | PASS / PASS / FAIL |
| RD2 renderer's white spine factor drifts from 0.002252 to 0.0025 | PASS / PASS / **PASS** | PASS / PASS / FAIL |
| RD3 cover rendered without bleed | PASS / PASS / FAIL\* | PASS / PASS / FAIL |
| RD4 every interior page at 6.125 × 9.25 in | FAIL / **PASS** / PASS | FAIL / FAIL / PASS |
| RD5 one 5.5 × 8.5 page, landing on page 60 (manuscript raw HTML; engine unchanged) | **PASS** / PASS / PASS | FAIL / PASS / PASS |
| RD6 image pulled 1 in past the margin and off the page edge (manuscript raw HTML) | PASS / **PASS** / PASS | PASS / FAIL / PASS |

\* v1.8.1 failed RD3 only because the bleed-less cover overflowed onto 2 pages (`cp == 1`). Its geometry half measured 884.88 pt against its own expected 885.41 pt, and would have passed.

v1.8.1's trim gate was alive in exactly one case: the whole interior at the wrong size (RD4). That case needs the engine's own CSS to change, and no test input can reach it. This is why the harness could not nominate a test, and reported "designated 0/ANY red=0".

## 2. What was ported, and from where

The source is `engine/spiderweb_package.py` v1.1 (sha256 `45b0f1dc…`), which was not changed. The user measured it at 26 BITES / 0 DEAD_CONTROL; that is their figure and was not re-measured here.

| v1.8.2 function (line) | Ported from spiderweb_package.py | What it measures | Where EXPECTED now comes from |
|---|---|---|---|
| `gate_trim_size` (392) | `check_interior` → `interior_trim` (lines 311–318) | The MediaBox **and** TrimBox of **every** page, within ±0.5 pt. | the declared trim |
| `gate_single_pages_no_bleed` (456) + `_placed_images` (411) | `interior_margins` (lines 340–372; image boxes at line 347; `MIN_OUTSIDE_IN = 0.25` at line 103) | FAIL on any of: a spread, landscape or rotated page; a page box beyond trim; a placed image within 0.25 in of an edge (inline images and images inside form XObjects count too); a declared bleed. | the declaration (`bleed`) + `STORE_PRINT_SPEC` |
| `gate_cover_geometry` (502) | `check_cover` → `cover_pdf_valid` + `cover_geometry` (lines 452–467; `COVER_TOLERANCE_IN = 0.01` at line 104) | Exactly 1 page, and full wrap = bleed + trim_w + pages × spine(paper) + trim_w + bleed, within ±0.01 in. The page count is **re-measured from the interior PDF**. | declared trim and paper + `STORE_PRINT_SPEC`; never the renderer's `width`/`height` |
| `declared_print_spec` (339), `STORE_PRINT_SPEC` (147) | new | The declaration, in priority order: `--book-profile` (the same JSON as spiderweb's `books/*.json`: `trim_in`, `paper`, `bleed`), then `--trim`/`--paper`, then the store default 6 × 9 white. The source used is recorded in PREFLIGHT.json under `print_declaration.source`. | — |

The gates are wired in at line 1313 (the declaration) and at lines 1358, 1388 and 1396 (the three gates).

**I ported the logic, not the reference.**
- spiderweb_package takes its spine factor and bleed from the pinned canonical engine (`eng.SPINE_FACTOR`, `eng.BLEED`, line 462). That is independent there, because the files it checks were typeset by another tool.
- Inside the renderer, the same constant would be self-reference again; drift RD2 shows this. So v1.8.2 takes EXPECTED from a separate `STORE_PRINT_SPEC` table:
  - bleed 0.125 in;
  - spine per page: white 0.002252, cream 0.0025, premium colour 0.002347, standard colour 0.002252;
  - tolerances.
- No gate reads the renderer's own `SPINE_FACTOR`, `BLEED` or `@page`.
- The renderer still renders 6 × 9 only. A declared trim of 5.5 × 8.5 now FAILs instead of passing by fiat. Measured: `--trim 5.5x8.5` gives exit 1 and FAILs all three gates; trim has 264 wrong boxes and the cover delta is +0.99 in (`dead_gates_evidence/declared_trim_55/`).

**Instrument check.** spiderweb measures with PyMuPDF. v1.8.2 measures with pypdf, which is already in the engine's venv; PyMuPDF is not. So I checked the port against the original on the same files (`control_arm/port_fidelity_v182.py`, run under C:\Python315, which has both libraries):
- trim: 31/31 PDFs got the same verdict (7 of them FAIL);
- cover: 17/17 covers got the same verdict and the same delta (4 FAIL);
- image boxes: all 7 boxes PyMuPDF found matched the v1.8.2 walker within 1 pt, with 0 unmatched in either direction. Near-edge pages agree in 31/31 files.
- **Johan's real r15 upload set:** interior `6172fdfa…` (196 pages) and paperback cover `e909f463…` PASS on both engines. The cover delta is 0.0000 in on both (`dead_gates_evidence/PORT_FIDELITY_WWW_I_r15.json`).

**Fail-closed.** A gate that cannot measure (an unreadable file, a missing cover) returns FAIL, never a made-up PASS.

**Kept from the original.**
- v1.8.2 stamps its own `engine_file` and `engine_sha256` into every PREFLIGHT, refusals included (lines 157, 209, 1274), the same way spiderweb v1.1 does (line 595).
- spiderweb_package.py itself is byte-identical, so its negation- and hold-aware founder parser and its own sha stamp are kept exactly. §6 re-checks both.

## 3. Proof

### 3.1 Test suites (reported as separate numbers)

- **Unit suite** `tests/test_gate_units_v182.py`: **10/10 PASS**.
  - U01–U07 are ported from v181.
  - U08 (trim, 34 assertions), U09 (single pages, 58) and U10 (cover, 33) plant defects and also carry positive controls. Examples: page 5 smaller; page 7 with a wrong TrimBox; an image inside a form XObject; an inline image; an image exactly at the 0.25 in limit (PASS); a Chromium-rounded cover at −0.0073 in (PASS); a cover made for 100 pages against 132; a cream cover against a white declaration; a 2-page cover; 5.5 × 8.5 declared and built (PASS).
- **End-to-end suite** `tests/test_failclosed_e2e_v182.py`, which drives the real CLI and real Chromium builds: **15/15 PASS**.
  - The assertions in E00–E11 are unchanged.
  - Three single-defect builds are new. Each defect is planted only through a real engine input:
    - **E12**: raw HTML in Chapter 6 puts one page at 5.5 × 8.5 (page 60). It must FAIL exactly `trim_size`, exit 1 and be quarantined, and the bad page must lie beyond page 3.
    - **E13**: an image pulled past the left margin in Chapter 2. It must FAIL exactly `single_pages_no_bleed`.
    - **E14**: the profile declares cream paper and the covers are built for white. It must FAIL exactly `cover_geometry`. Its positive control, PROFILE_OK (a white-paper profile), must exit 0 with an empty fail list.
- With the two original authors' suites added (adapted 11/11, prodart 9/9), the unmutated baseline is **45/45 tests and 988 assertions**.

### 3.2 Control arm

**Order of work, proven by file times:**
1. The original hash list was taken at 00:38:30Z. It contains no v1.8.2.
2. The criteria (`control_arm/PREDECLARED_DEAD_GATES_2026-12-10.json`) were written at 00:39:17Z, before any v1.8.2 code. They have not been edited since.
3. `…_ADDENDUM_A_2026-12-10.json` (final at 01:22:16Z) pinned the subject, the harness, the battery, the designated tests and the predicted tally. It also discloses every development run made before it.
4. The first run started at 01:22:28Z.

**The harness** is `control_arm/run_control_arm_v2.py`, a copy of v1 (v1 is unchanged). It keeps v1's mutation operator and verdict rules, and adds four things:
- it refuses to run if any pinned hash differs;
- it re-hashes the subject at the start and the end of the run;
- it verifies that every mutant was applied;
- it writes determinism vectors.

| | CA_RUN_002 (v1.8.1, harness v1) | CA_RUN_003 (v1.8.2, harness v2) |
|---|---|---|
| Subject sha256 | `1b47b7b6…572c88` | `977c5173…f14a02a`; start = end = pin |
| Unmutated baseline | 39/39 green | **45/45 green** |
| NOOP / KILL controls | 0 red / all red | 0 red / all 4 suites red |
| `trim_size` | DEAD_CONTROL, designated 0/ANY, red 0 | **BITES**, 2/2 (U08, E12) |
| `single_pages_no_bleed` | DEAD_CONTROL, 0/ANY, red 0 | **BITES**, 2/2 (U09, E13) |
| `cover_geometry` | DEAD_CONTROL, 0/ANY, red 0 | **BITES**, 2/2 (U10, E14) |
| Other 28 gates, 3 machinery arms and the real-v1.8 arm | 30 BITES, 2 NOT_EXECUTED | 30 BITES, 2 NOT_EXECUTED. The machinery arms were tightened so E12–E14 must also go red; they scored 14/14, 9/9 and 14/14, and V18_REAL scored 14/14. |
| **Tally (BITES / PARTIAL / DEAD_CONTROL / NOT_EXECUTED)** | **30 / 0 / 3 / 2** | **33 / 0 / 0 / 2** |

- All 37 arms passed `applied_verified`. The 36 generated mutants (NOOP and KILL included) were each re-hashed on disk and checked for their wrap. The V18_REAL arm's file matched its pinned sha.
- The harness exits 1 because not every arm BITES. The two NOT_EXECUTED arms keep it there by design.
- Records: `CA/CA_RUN_003/RUN_RECORD.json`, `CONTROL_ARM_RESULTS.json` and `SUBJECT.sha256`; console in `runs/CA_RUN_003.console.txt`.

### 3.3 Determinism: the same subject hash, run twice

**PENDING: CA_RUN_004 was still running when this section was written. It is filled in below once the run finishes.**

## 4. The two NOT_EXECUTED gates, and Java

**No Java anywhere.**
- Windows: `where java` finds nothing, and there is no JDK or JRE under Program Files.
- WSL Ubuntu-24.04 (running): `java: not found`.
- No epubcheck jar exists in the engine folder, and WWW_I's profile has `"epubcheck_jar": null`.

**What the arm proves without Java.** The mutant turns E00 red because E00 asserts the honest `UNAVAILABLE` result. That only proves the engine does not fake a PASS. EPUBCheck itself never ran, so the verdict is NOT_EXECUTED, as predeclared.

**What a JRE would buy.**
- EPUBCheck 5.2.1 would check full EPUB 3 conformance: schema validation of every OPF, XHTML and nav file; manifest and spine consistency; broken internal links and fragment ids; missing or undeclared resources; wrong media types. The engines here check only structure and the nav document.
- The two gates would become executable, so they could be control-armed.

**What it would NOT buy.**
- **It would not catch a missing declared cover.** EPUBCheck 5.2.1 passed AMC III's coverless EPUB at 0/0/0. That was the package's own run on 8 Nov, cited from `_ESTATE_MAP_2026-12-10/00_HARDENING_PLAN.md` line 80; it was not re-run here. A cover declaration is optional in EPUB 3, but KDP wants one.
- Measured tonight on that very file (`ef2c335d…`, the Desktop copy):
  - `spiderweb_package.py` lines 518–519: **FAIL**, "no cover image declared in the package";
  - v1.8.1 and v1.8.2 `epub_nav_check`: PASS.
- Also measured: **the publish pipeline's own EPUB declares no cover either** (spiderweb FAIL, nav check PASS). EPUBCheck would miss that as well. Evidence: `dead_gates_evidence/EPUB_DECLARED_COVER_CHECK.json`.
- EPUBCheck also says nothing about print geometry, Kindle rendering (Kindle Previewer's job) or content.

**Recommendation: install it, as a portable copy, if Johan agrees.**
- **The deciding reason:** spiderweb.cmd in RELEASE mode treats UNAVAILABLE as never PASS (spiderweb_package.py lines 11 and 143). **The Kindle format therefore can never be READY without Java.** Tonight's r15 run shows it: `KINDLE BLOCKED … 'kindle.epubcheck': 'UNAVAILABLE'`.
- **How:** unpack a JRE zip (an LTS release such as Temurin 21) under `runtime\`, add `epubcheck-5.2.1.jar`, and set `epubcheck_jar` in the book profile. Record both sha256 values. This needs no admin rights and changes nothing system-wide. It is a download, not an upload.
- I have not installed anything; this is Johan's decision. Whatever he decides, keep line 518: it is the check that actually catches the missing cover.

## 5. Which engine Johan should run for a real book

**Run `spiderweb.cmd`** (spiderweb_package.py v1.1, sha256 `45b0f1dc…`).
- It checks the exact files he uploads.
- Its trim, margin and cover-geometry checks were always live.
- The dead gates never touched it. From v1.8.1 it borrows only `band_for`, `BLEED`, `SPINE_FACTOR`, `epub_nav_check`, `epubcheck`, `gate_active_content`, `pdf_fonts_embedded` and `PIPELINE_VERSION`. The three dead gates were inline in `build()` and cannot be called.
- It has the founder-decision parser, the declared-cover EPUB check and the engine-sha stamp.

**Never use publish_pipeline v1.8.1 for anything that will be printed.**

**To build a new candidate from a markdown manuscript**, use v1.8.2. Then run spiderweb.cmd on its output before uploading, because v1.8.2 still:
- writes an EPUB with no declared cover;
- writes only a placeholder paperback cover;
- renders 6 × 9 only.

## 6. Preserved features: re-checked, and one hole found

**Engine sha stamp.** The PREFLIGHT from tonight's r15 run carries `engine_sha256 45b0f1dc…`, which matches the file as it is now.

**Founder parser**, tested with 10 synthetic decision files (`dead_gates_evidence/PRESERVED_FEATURES_SPIDERWEB_v1.1.json`):
- "RT-537: not authorised." and "RT-537 is not ready." → FAIL (not decided).
- "not authorised to close", "not ready to close", "Do not close" and "Hold" → FAIL (held).
- "RT-537: close." → PASS. This is the positive control.
- Another gate's close, or a TEST_ONLY marker → FAIL.

**The hole (fail-open; NOT fixed).** The parser reads one sentence at a time. A refusal in the next sentence that does not repeat the gate ID is invisible to it, and a question counts as a close. All five of these read as approvals (`dead_gates_evidence/FOUNDER_PARSER_QUESTION_FORM.json`):
- "Close RT-537? No." → PASS
- "Should I close RT-537? Not yet." → PASS
- "RT-537 close? No - keep it open." → PASS
- "RT-537: close? No, keep it open." → PASS
- "Close RT-537. Actually no, hold it." → PASS

spiderweb_package.py stays byte-identical under Johan's rules. Until a v1.2 copy fixes this, write each decision as one plain sentence per gate, such as "RT-537: close.", and put any hold in the same sentence as the gate ID.

## 7. Originals: byte-identical check

`control_arm/verify_originals.py` re-hashed everything on the two lists taken at 00:38:30Z, plus 4 named files: **113 of 114 identical.**

**Identical:**
- v1.8.1 `1b47b7b6…`
- spiderweb_package.py `45b0f1dc…`
- run_control_arm.py `773fef8c…`
- test_failclosed_e2e.py `b442d3cd…`
- test_gate_units_v181.py `9f03b96f…`
- spiderweb.cmd
- all 75 fixture files
- the preserved v1.8 file
- both authors' suites
- AMC III's EPUB

**The one difference: `books/WWW_I.json`.**
- Another seat changed it at 00:45:15Z (19:45:15 EST) while repointing to r15, seven minutes after my before-list was taken.
- That seat's backup, `books/WWW_I.json.BEFORE_r15_REPOINT_2026-12-10.bak`, hashes to my before-value `31e0cf21…`.
- This work never wrote under `books/`.

## 8. Limits: not done, or not proven

- **KDP odd-to-even page rounding** (estate defect D1) is in neither engine. The cover formula uses the raw page count; the port matches spiderweb exactly, including this.
- **Cover tolerance.** The 0.01 in tolerance absorbed Chromium's whole-unit rounding (max |delta| 0.0073 in) at 14, 58, 110, 111, 126, 127, 130, 132, 133 and 196 pages. It is not proven for every page count.
- **KDP spec files.** `KDP_PRINT_SPEC_VERIFIED*` and `kdp_print_validate.py` were not found; the search timed out. The spine factors come from `_GRAND_CASTLE/SPIDERWEB_CAPABILITY_EXPANSION_PLAN.md` and equal v1.8.1's renderer table.
- **No real-book build yet.** v1.8.2 is proven on synthetic fixtures, and by reading real files (WWW_I r15 and the AMC packages). It has not built a real book.
- **Untouched:** nothing was installed, sent or uploaded, and nothing was deleted or moved.

## 9. Files written (all new)

- **Engine:** `engine/publish_pipeline_v1.8.2_livegates.py`
- **Tests:**
  - `tests/test_gate_units_v182.py`
  - `tests/test_failclosed_e2e_v182.py` (a copy of test_failclosed_e2e.py, with E12–E14 added)
- **control_arm/:**
  - criteria: `PREDECLARED_DEAD_GATES_2026-12-10.json`, `PREDECLARED_DEAD_GATES_ADDENDUM_A_2026-12-10.json`
  - harness and fixtures: `run_control_arm_v2.py`, `make_fixtures_v182.py`, `fixtures_v182/`
  - probes and checks: `renderer_drift_probe.py`, `port_fidelity_v182.py`, `port_fidelity_www_i_r15.py`, `image_instrument_www_i.py`, `epub_cover_declaration_check.py`, `preserved_features_probe.py`, `verify_originals.py`, `compare_runs.py`
- **CA/:** `CA_RUN_003/`, `CA_RUN_004/`, `DEV_PRECHECK_v182_1/` (a baseline-only pre-check, never a verdict)
- **runs/:** `CA_RUN_003.console.txt`, `CA_RUN_004.console.txt`, `DEV_PRECHECK_v182_1.console.txt`
- **dead_gates_evidence/:**
  - folders: `renderer_drift/`, `unit_planted_pdfs/`, `probe_chromium/`, `dev_scripts/`, `declared_trim_55/`
  - the JSON results
  - the two before-hash lists

# 00 — DEAD GATES FIXED · publish pipeline v1.8.2 · 10–11 Dec 2026

This document is updated as the work goes on. **Any line marked NOT TESTED has not been measured yet.**

## 0. Headline result (measured)

**The three print gates can now fail.** `trim_size`, `single_pages_no_bleed` and `cover_geometry` went from DEAD_CONTROL in v1.8.1 to BITES in v1.8.2.

| | CA_RUN_002 (v1.8.1, before) | **CA_RUN_003 (v1.8.2)** | CA_RUN_004 (v1.8.2, repeat) |
|---|---|---|---|
| Tally BITES / PARTIAL / DEAD_CONTROL / NOT_EXECUTED | 30 / 0 / **3** / 2 | **33 / 0 / 0 / 2** | 33 / 0 / 0 / 2 |
| Unmutated baseline | 39/39 green | **45/45 green, 988 assertions** (`unmutated all_pass True`) | 45/45 green |
| `verdicts_void` | False | **False** | False |
| Subject sha256 | `1b47b7b6…572c88` | **`977c5173d5f3dca960bc3f793d92eda953173e9dd304b711850d39602f14a02a`**, identical at start and end, equal to the pin | same, at start and end |
| Battery unchanged / all mutants applied | — | True / True | True / True |
| Determinism vectors | — | verdicts **`a4128816…`** (37 rows); outcomes **`62e62a8f…`** (1680 rows) | **identical** |

- **DEAD_CONTROL went from 3 to 0, and BITES from 30 to 33.** The three arms that moved are exactly `trim_size`, `single_pages_no_bleed` and `cover_geometry`. When each gate is disabled, both of its designated tests go red: U08+E12, U09+E13 and U10+E14.
- **harness_exit=1 is the correct fail-closed result, not a failure.** The harness exits 0 only when every arm BITES. The two NOT_EXECUTED arms (`epubcheck` and `epubcheck_traceability`) keep it at 1, because there was no Java on this host when the runs were made. This was predicted in advance.
- **Determinism: shown.** CA_RUN_003 (01:22:28Z–02:05:32Z) and CA_RUN_004 (02:05:44Z–02:27:01Z) ran with the same pinned subject hash, the same harness and the same battery, with no edits between them.
  - 0 of 37 verdict rows differ, and 0 of 1680 per-test outcomes differ.
  - The subject hash was the same at all four readings.
  - Evidence: `dead_gates_evidence/DETERMINISM_CA_RUN_003_vs_004.json`.
  - The earlier "three identical runs" had subject hashes 828871c8, e39fe574 and 45b0f1dc. That proves regression safety, not determinism.
- **The Java battery (all 35 gates, with EPUBCheck) is running now as CA_RUN_005**, predeclared in Addendum B with a predicted tally of 35/0/0/0. **Its result: NOT TESTED yet.**

## 1. Root cause: Johan's hypothesis, tested gate by gate

Hypothesis: "each dead gate compares a value against itself." **It is true for one gate. The other two were blind for different reasons.**

| Gate (v1.8.1) | The comparison, quoted | EXPECTED from | ACTUAL from | Independent? |
|---|---|---|---|---|
| `trim_size`, `engine/publish_pipeline_v1.8.1_failclosed.py` line 1117 | `"PASS" if sizes and all(abs(w - 432) < 1 and abs(h - 648) < 1 for w, h in sizes) else "FAIL"` | the literal 432 × 648 pt | `pdf_pages()` line 238: the MediaBox of `r.pages[:3]`, **the first 3 pages only** | The value is independent (a constant). But the renderer hard-codes the same 6 × 9 (line 302, `@page {{ size: 6in 9in; …`), no input declares a trim, and pages 4–N are never read. |
| `single_pages_no_bleed`, line 1147 | `{"result": "PASS", "detail": "one page per PDF page at trim size; no bleed (no bleeding images)"}` | none | none | Nothing is measured. It is a hard-coded PASS (self-attestation). |
| `cover_geometry`, lines 1151–1155 | line 1151 computes `width`/`height`, line 1152 renders the cover at that size, line 1155 checks `cp == 1 and abs(csz[0][0] - width * 72) < 1 and abs(csz[0][1] - height * 72) < 1` | `width`/`height`, the variables handed to the renderer one line earlier | the cover rendered from them | **No: exactly Johan's mechanism.** Only the `cp == 1` page-count clause is live. |

**Renderer-drift probe (measured).** Only the renderer was changed, never the assertion, in throw-away copies of each engine. Every build then ran the same synthetic book through the real CLI. Script: `control_arm/renderer_drift_probe.py`; results: `dead_gates_evidence/renderer_drift/`. Cells read trim / single / cover.

| Drift | v1.8.1 | v1.8.2 |
|---|---|---|
| RD0 none (control) | PASS / PASS / PASS | PASS / PASS / PASS |
| RD1 cover rendered for 40 extra pages | PASS / PASS / **PASS** | PASS / PASS / FAIL |
| RD2 renderer white spine factor 0.002252 → 0.0025 | PASS / PASS / **PASS** | PASS / PASS / FAIL |
| RD3 cover rendered without bleed | PASS / PASS / FAIL\* | PASS / PASS / FAIL |
| RD4 every interior page at 6.125 × 9.25 in | FAIL / **PASS** / PASS | FAIL / FAIL / PASS |
| RD5 one 5.5 × 8.5 page at page 60 (from the manuscript) | **PASS** / PASS / PASS | FAIL / PASS / PASS |
| RD6 image pulled off the page edge (from the manuscript) | PASS / **PASS** / PASS | PASS / FAIL / PASS |

\* v1.8.1 failed RD3 only because the cover overflowed onto 2 pages. Its geometry half (884.88 pt measured against its own expected 885.41 pt) would have passed.

## 2. What was ported, and from where

Everything below was ported from `engine/spiderweb_package.py` v1.1 (sha256 `45b0f1dc…`, left unchanged) into the new file `engine/publish_pipeline_v1.8.2_livegates.py`.

| v1.8.2 (line) | Ported from spiderweb_package.py | Measures | EXPECTED from |
|---|---|---|---|
| `gate_trim_size` (392) | `interior_trim` (311–318) | MediaBox **and** TrimBox of **every** page, ±0.5 pt | the declared trim |
| `gate_single_pages_no_bleed` (456), `_placed_images` (411) | `interior_margins` (340–372; `MIN_OUTSIDE_IN` line 103) | spread, landscape or rotated pages; boxes beyond trim; images within 0.25 in of an edge (inline and form XObjects included); a declared bleed | the declaration + `STORE_PRINT_SPEC` |
| `gate_cover_geometry` (502) | `check_cover`: `cover_pdf_valid` + `cover_geometry` (452–467; `COVER_TOLERANCE_IN` line 104) | exactly 1 page; KDP full-wrap formula ±0.01 in, with the page count **re-measured from the interior PDF** | declared trim and paper + `STORE_PRINT_SPEC`; never the renderer's `width`/`height` |
| `declared_print_spec` (339), `STORE_PRINT_SPEC` (147) | new | Declaration priority: `--book-profile` (spiderweb's JSON) > `--trim` / `--paper` > store default 6 × 9 white. The source is recorded in PREFLIGHT `print_declaration.source` | — |

- **The logic was ported, not the reference.** spiderweb reads its spine factor and bleed from the pinned canonical engine (line 462). That is independent there, because the files it checks were typeset elsewhere. Inside the renderer, the same constant would be self-reference again (drift RD2), so v1.8.2 uses a separate table.
- A declared 5.5 × 8.5 now FAILs all three gates instead of passing by fiat (exit 1; `dead_gates_evidence/declared_trim_55/`).
- The port matches the original on the same files:
  - 31/31 trim verdicts;
  - 17/17 cover verdicts and deltas;
  - 7/7 image boxes within 1 pt;
  - the real r15 upload set PASSes on both engines, cover delta 0.0000 in (`dead_gates_evidence/PORT_FIDELITY_*.json`).
- **Kept:**
  - v1.8.2 stamps its own `engine_sha256` into every PREFLIGHT (lines 157, 209, 1274), as spiderweb v1.1 does at line 595.
  - spiderweb_package.py is byte-identical.

## 3. Test suites (separate numbers)

- Unit suite `tests/test_gate_units_v182.py`: 10/10.
- End-to-end suite `tests/test_failclosed_e2e_v182.py` (real CLI, real Chromium): 15/15. E12–E14 are single-defect builds planted only through real engine inputs.
- The authors' two suites: 11/11 and 9/9.
- Baseline total: **45/45 tests, 988 assertions.**

## 4. Java and EPUBCheck: the two NOT_EXECUTED gates

### 4.1 The tools (measured)

Source: the sister seat's download, `…\_BOOK_PRODUCTION_2026-12-10\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\_work\tools`. There is no other Java on this machine.
- **Nothing was installed.** Both tools ran in place, with the JRE `bin` folder put first on PATH for our processes only.
- The tools-folder tree hash `5c56e523…` (365 files) was identical before and after use. The harness re-checks it at the start and end of every run.

| Tool | Version (from its version flag) | sha256 | Provenance |
|---|---|---|---|
| `jdk-21.0.13.1+2-jre\bin\java.exe` | `openjdk version "21.0.13.1" 2026-11-17 LTS`, Temurin-21.0.13.1+2 (Eclipse Adoptium JRE) | `780196e053dbbcedd94682aa755d6af037a8fe844ae7e687f4ec10c109cbbcd0` | Byte-identical to its member in `temurin21-jre.zip`. That zip's sha256 `e15ee1e5…fc6c1` **equals Adoptium's official checksum** (api.adoptium.net). |
| `epubcheck-5.2.1\epubcheck.jar` | `EPUBCheck v5.2.1` | `11221853fa244592845210df9b6ce401f516aeae3775a3c086e29fbe41832837` | Byte-identical to its member in `epubcheck-5.2.1.zip` (`0532f629…`). That zip's size, 31,821,963 bytes, equals the official GitHub release asset. GitHub publishes no digest, so this is **size-matched, not digest-matched.** |

### 4.2 Both gates run on real EPUBs (measured)

The pipeline's own gate function `epubcheck()` (v1.8.2 line 592) gave **9/9 PASS at 0 fatal / 0 errors / 0 warnings / 0 infos, with no messages at all**. The nine EPUBs were:
- **AMC III's coverless upload EPUB `ef2c335d…`.** This reproduces the 0/0/0 result here, with the same 5.2.1.
- WWW_I's r15 and r12 Kindle EPUBs.
- The pipeline's own reader and traceability EPUBs.
- 4 A4 package EPUBs.

On the same files, **spiderweb_package.py lines 518–519 FAIL** AMC III, both pipeline EPUBs and all 4 A4 EPUBs ("no cover image declared in the package"), and PASS WWW_I. Evidence: `dead_gates_evidence/epubcheck_real_3/`.

### 4.3 What EPUBCheck buys, and what it does NOT

- **It buys EPUB 3 conformance.** That covers well-formed XML, XHTML/OPF/nav schema validity, manifest and spine consistency, broken internal links and fragments, and missing or undeclared resources. This run showed it catching malformed raw HTML that the engine's own checks let through (§4.4).
- It also lets spiderweb.cmd mark Kindle READY at all. In RELEASE mode, UNAVAILABLE is never PASS (spiderweb_package.py lines 11 and 143).
- **It does NOT see a missing declared cover.** 5.2.1 passed AMC III's coverless EPUB at 0 fatal / 0 errors / 0 warnings, re-measured here. **The check that catches it is spiderweb_package.py line 518, which needs no Java.** That check stays the authoritative cover assertion whatever EPUBCheck says.
- It also does not cover print geometry, Kindle rendering (Kindle Previewer's job) or content.

### 4.4 The two Java test failures, diagnosed (measured)

The first Java dev run (`tests/test_failclosed_e2e_v182j.py`) passed 14/17. E00–E11 passed; E12, E13 and E15 failed.

I re-ran EPUBCheck directly on every fixture EPUB with the exact command the gate uses, `java -jar epubcheck.jar <epub>`. Full stdout is in `dead_gates_evidence/epubcheck_raw/`.

| Fixture EPUB (reader + traceability) | Real exit | EPUBCheck stdout, quoted | Verdict |
|---|---|---|---|
| E12 TRIM_NP | **1, 1** | `ERROR(RSC-005): …/EPUB/text/ch007.xhtml(15,8): Error while parsing file: element "style" not allowed here` · `Messages: 0 fatals / 1 error / 0 warnings / 0 infos` | **A genuine spec violation:** a `<style>` block is not allowed in an XHTML body. The fixture was never clean, because nothing had ever checked it. |
| E13 BLEED_IMG | **1, 1** | `FATAL(RSC-016): …/EPUB/text/ch003.xhtml(15,13): Fatal Error while parsing file: Attribute name "alt" associated with an element type "img" must be followed by the ' = ' character.` · `Messages: 1 fatal / 0 errors / 0 warnings / 0 infos` | **A genuine violation:** the fixture's `alt=""` came out as a bare HTML attribute, which is not well-formed XML. The fixture was never clean. |
| E15 EPUB_TRACE | **0, 0** | `No errors or warnings detected.` · `Messages: 0 fatals / 0 errors / 0 warnings / 0 infos` | **Case (b): the mutation was too weak.** `<bogus-element>` is legal HTML, because a hyphenated name is a valid custom element (U11 confirmed this directly). Not (a): the section reached the traceability EPUB. Not (c): EPUBCheck's exit code and its Messages line agree with the gate's parse. |
| B_PASS (clean build) | 0, 0 | `No errors or warnings detected.` | clean |

- **Parser versus exit code.** On all 8 invocations, exit 1 coincides with errors+fatals > 0 and a gate FAIL, and exit 0 coincides with 0/0 and a gate PASS.
- **No over-firing found.** All 9 real EPUBs and the clean build passed with no message.

**Fixes.** These are new fixtures in `control_arm/fixtures_v182j2/`, written by `make_fixtures_v182j2.py`. The old fixtures are kept. Each new fixture was proven through the real CLI with EPUBCheck in `dead_gates_evidence/fixture_epub_clean_probe_1/`:

| Fixture | Change | Real-CLI result |
|---|---|---|
| TRIM_NAMED_PAGE | the @page rule now comes from `<link rel="stylesheet" href="data:text/css,…" />`, which is allowed in the body | fail = `['trim_size']` only; page 60 at 396 × 612; both EPUBs exit 0 |
| BLEED_IMAGE | non-empty alt and a self-closing tag | fail = `['single_pages_no_bleed']` only; both EPUBs exit 0 |
| TRACE_ONLY_INVALID | `<bogus>` (no hyphen, so neither an HTML element nor a custom element) | fail = `['epubcheck_traceability']` only; traceability EPUB **exit 1**, `Messages: 0 fatals / 1 error`, `ERROR(RSC-005) … ch014.xhtml(15,68)`; reader EPUB exit 0 |
| READER_ONLY_INVALID | unchanged: a cross-reference into a section the reader edition drops | fail = `['epubcheck']` only (E16 already passed) |

- **Expected-lists changed: 0.** Every assertion is unchanged. E12, E13, E15 and E16 still demand that exactly their one gate FAILs, now with EPUBCheck running on every build.
- U11's plant changed from `<bogus-element>` to `<bogus>`. The legal custom element is kept as an extra positive control, which must PASS. The new suites are `tests/*_v182j2.py`.
- **So `epubcheck_traceability` can refuse, and so can `epubcheck`.** That was shown in dev runs.
- Dev pre-check with harness v3 (`runs/DEV_PRECHECK_v182j2_2.console.txt`): unmutated Java battery **48/48 green** (adapted 11, prodart 9, e2e 17, units 11).
- **The control-arm proof (CA_RUN_005) and its determinism repeat (CA_RUN_006): NOT TESTED yet.**

### 4.5 Defect in the EPUBCheck gate itself (code read)

v1.8.2 line 599, unchanged from v1.8.1, labels every result `"tool": "EPUBCheck 5.1.0"`. The label is hard-coded, but 5.2.1 actually ran. I did not fix it, because changing the file would change the pinned subject hash.

## 5. Engine defects (spiderweb_package.py v1.1, left byte-identical)

1. **Specialist gates `SG-###` are invisible, and the engine FAILS OPEN on them (measured). This is the largest hole.**
   - **Where:** `open_gates_from()` (lines 252–260) reads only the metadata status line plus the gate-decision file. It collects only `\bRT-\d{3}\b`, and only inside a "WAITS FOR YOUR (GATE) DECISION(S) (…)" phrase. `check_founder_decision()` then returns **PASS** on an empty list (line 271).
   - **Probe results** (`control_arm/sg_namespace_and_epubcheck_messages.py`, `dead_gates_evidence/SG_NAMESPACE_AND_EPUBCHECK_MESSAGES.json`):

     | Metadata status line | Gates seen | `founder_release_decision` |
     |---|---|---|
     | `WAITS FOR YOUR DECISION (SG-101)` | `[]` | **PASS** |
     | SG gate in other wording | `[]` | **PASS** |
     | `Gate RT-537 is still open; Johan must decide` | `[]` | **PASS** |
     | `RT-1234` | `[]` | **PASS** |
     | No gate line at all | `[]` | **PASS** |
     | `WAITS FOR YOUR DECISION (RT-537)` | `['RT-537']` | FAIL (correct) |

     **Any gate the reader cannot see is treated as "no gate", so the result is a release PASS.**
   - **Can it be taught?** Yes, with three changes:
     - widen the ID pattern at line 259 to `\b(?:RT|SG)-\d{2,4}\b`;
     - read SPECIALIST_GATES.csv and require every mapped RT row to be decided as well;
     - make line 271 FAIL unless the metadata states explicitly that no gate waits.

     **NOT IMPLEMENTED.** The file stays byte-identical; the fix needs a v1.2 copy with its own control arm.
   - The Book IV seat counted 113 SG gates across 33 books. That is their figure and was not re-counted here.
2. **SPECIALIST_GATES.csv is never read.** It links the two namespaces: SG-03 → RT-010 and RT-536; SG-101 → RT-537; SG-102 → RT-538. Copies were found under `WWW_20_EVIDENCE_BEFORE_CONFIDENCE\_work\source\handoff\05_FINDINGS_AND_CORRECTIONS\` and the same path in `WWW_21_AI_DRIVERS_LICENCE`. Book IV's workaround (naming RT-198) covers one book only.
3. **"waive" is refused (measured).** "RT-537: waived." → FAIL (not decided). "I waive RT-537 in writing and accept the risk." → FAIL. "RT-537: close." → PASS. Only `clos(e|ed|es|ing)` counts (line 265). This is fail-closed, but a decision written in the register's own vocabulary is silently refused.
4. **A question counts as a close (measured, fail-open).** "Close RT-537? No." → PASS. 5 of 5 variants were read as approvals (`dead_gates_evidence/FOUNDER_PARSER_QUESTION_FORM.json`).
5. The publish pipeline's own EPUBs declare no cover (measured, §4.2).

## 6. Which engine Johan should run

**For a real book, Johan should run `spiderweb.cmd` (spiderweb_package.py v1.1), never publish_pipeline v1.8.1. Until defect 5.1 is fixed, he must check by hand that every SG-### gate of the book is also named as an RT-### row in the "WAITS FOR YOUR DECISION (…)" line of its metadata.**

## 7. Originals

- 113 of 114 hashed files are byte-identical to the lists taken at 00:38:30Z.
- The exception is `books/WWW_I.json`. Another seat repointed it at 00:45:15Z, and its own backup hashes to my before-value `31e0cf21…`.
- The sister seat's tools are unchanged.
- Nothing was installed, sent, uploaded, deleted or moved.

## 8. NOT TESTED / open

- CA_RUN_005 (all 35 gates with Java) and CA_RUN_006 (determinism repeat): running or pending.
- The SG-### / waive / question-form parser fixes: NOT IMPLEMENTED.
- KDP odd-to-even page rounding (D1) is in neither engine.
- The cover tolerance is proven at only 10 page counts.

# 00 — DEAD GATES FIXED · publish pipeline v1.8.2 · 10–11 Dec 2026

This document is updated as the work goes on. **Any line marked NOT TESTED has not been measured yet.**

## 0. Headline result (measured)

**The three print gates can now fail.** `trim_size`, `single_pages_no_bleed` and `cover_geometry` scored DEAD_CONTROL in v1.8.1 and BITES in v1.8.2.

| | CA_RUN_002 (v1.8.1, before) | **CA_RUN_003 (v1.8.2)** | CA_RUN_004 (v1.8.2, repeat) |
|---|---|---|---|
| Tally: BITES / PARTIAL / DEAD_CONTROL / NOT_EXECUTED | 30 / 0 / **3** / 2 | **33 / 0 / 0 / 2** | 33 / 0 / 0 / 2 |
| Unmutated baseline | 39/39 green | **45/45 green, 988 assertions** (`unmutated all_pass True`) | 45/45 green |
| `verdicts_void` | False | **False** | False |
| Subject sha256 | `1b47b7b6…572c88` | **`977c5173d5f3dca960bc3f793d92eda953173e9dd304b711850d39602f14a02a`**, identical at start and end, and equal to the pin | same, at start and end |
| Battery unchanged during the run / all mutants applied | — | True / True | True / True |
| Determinism vectors | — | verdicts **`a4128816…`** (37 rows); outcomes **`62e62a8f…`** (1680 rows) | **identical** |

- **DEAD_CONTROL went from 3 to 0, and BITES from 30 to 33.** The three arms that moved are exactly `trim_size`, `single_pages_no_bleed` and `cover_geometry`. When each gate is disabled, both of its designated tests go red: U08+E12, U09+E13 and U10+E14.
- **harness_exit=1 is the correct fail-closed result, not a failure.** The harness exits 0 only when every arm BITES. The two NOT_EXECUTED arms keep it at 1: `epubcheck` and `epubcheck_traceability` could not run because this host had no Java at run time. That outcome was predicted in the predeclaration.
- **Determinism: shown.** CA_RUN_003 (01:22:28Z–02:05:32Z) and CA_RUN_004 (02:05:44Z–02:27:01Z) ran against the same pinned subject hash, with the same harness and battery and no edits in between.
  - 0 of 37 verdict rows differ, and 0 of 1680 per-test outcomes differ.
  - The subject hash was the same at all four readings.
  - Evidence: `dead_gates_evidence/DETERMINISM_CA_RUN_003_vs_004.json`.
  - The earlier "three identical runs" had subject hashes 828871c8, e39fe574 and 45b0f1dc. Identical verdicts on three different files prove regression safety, not determinism.

## 1. Root cause: Johan's hypothesis, tested gate by gate

Hypothesis: "each dead gate compares a value against itself." **It holds for one gate. The other two were blind for different reasons.**

| Gate (v1.8.1) | The comparison, quoted | EXPECTED from | ACTUAL from | Independent? |
|---|---|---|---|---|
| `trim_size`, `engine/publish_pipeline_v1.8.1_failclosed.py` line 1117 | `"PASS" if sizes and all(abs(w - 432) < 1 and abs(h - 648) < 1 for w, h in sizes) else "FAIL"` | the literal 432 × 648 pt | `pdf_pages()` at line 238: MediaBox of `r.pages[:3]`, **the first 3 pages only** | The value is independent: it is a constant. But the renderer hard-codes the same 6 × 9 at line 302 (`@page {{ size: 6in 9in; …`), no input declares a trim, and pages 4–N are never read. |
| `single_pages_no_bleed`, line 1147 | `{"result": "PASS", "detail": "one page per PDF page at trim size; no bleed (no bleeding images)"}` | none | none | Nothing is measured. It is a hard-coded PASS: self-attestation, not self-comparison. |
| `cover_geometry`, lines 1151–1155 | Line 1151 computes `width`/`height`; line 1152 renders the cover at that size; line 1155 checks `cp == 1 and abs(csz[0][0] - width * 72) < 1 and abs(csz[0][1] - height * 72) < 1` | `width`/`height`, the variables handed to the renderer one line earlier | the MediaBox of the cover rendered from them | **No. This is exactly Johan's mechanism.** Only the `cp == 1` page-count clause is live. |

**Renderer-drift probe (measured).** Only the renderer was changed, never the assertion, in throw-away copies of each engine. The same synthetic book was then built through each copy's real command line (`control_arm/renderer_drift_probe.py`, results in `dead_gates_evidence/renderer_drift/`). Cells read trim / single / cover.

| Drift | v1.8.1 | v1.8.2 |
|---|---|---|
| RD0 none (control) | PASS / PASS / PASS | PASS / PASS / PASS |
| RD1 cover rendered for 40 extra pages | PASS / PASS / **PASS** | PASS / PASS / FAIL |
| RD2 renderer white spine factor 0.002252 → 0.0025 | PASS / PASS / **PASS** | PASS / PASS / FAIL |
| RD3 cover rendered without bleed | PASS / PASS / FAIL\* | PASS / PASS / FAIL |
| RD4 every interior page at 6.125 × 9.25 in | FAIL / **PASS** / PASS | FAIL / FAIL / PASS |
| RD5 one 5.5 × 8.5 page at page 60 (from the manuscript) | **PASS** / PASS / PASS | FAIL / PASS / PASS |
| RD6 image pulled off the page edge (from the manuscript) | PASS / **PASS** / PASS | PASS / FAIL / PASS |

\* v1.8.1 failed RD3 only because the cover overflowed onto 2 pages. Its geometry half measured 884.88 pt against its own expected 885.41 pt and would have passed.

## 2. What was ported, and from where

The source is `engine/spiderweb_package.py` v1.1 (sha256 `45b0f1dc…`, unchanged). The port went into the new file `engine/publish_pipeline_v1.8.2_livegates.py`.

| v1.8.2 (line) | Ported from spiderweb_package.py | Measures | EXPECTED from |
|---|---|---|---|
| `gate_trim_size` (392) | `interior_trim` (311–318) | MediaBox **and** TrimBox of **every** page, ±0.5 pt | the declared trim |
| `gate_single_pages_no_bleed` (456), `_placed_images` (411) | `interior_margins` (340–372; `MIN_OUTSIDE_IN` at line 103) | spread, landscape or rotated pages; boxes beyond trim; images within 0.25 in of an edge, including inline and form-XObject images; a declared bleed | the declaration + `STORE_PRINT_SPEC` |
| `gate_cover_geometry` (502) | `check_cover`: `cover_pdf_valid` + `cover_geometry` (452–467; `COVER_TOLERANCE_IN` at line 104) | exactly 1 page; KDP full-wrap formula ±0.01 in, with the page count **re-measured from the interior PDF** | declared trim and paper + `STORE_PRINT_SPEC`, never the renderer's `width`/`height` |
| `declared_print_spec` (339), `STORE_PRINT_SPEC` (147) | new | Declaration order: `--book-profile` (same JSON as spiderweb's `books/*.json`) > `--trim`/`--paper` > store default 6 × 9 white. The source is recorded in PREFLIGHT `print_declaration.source`. | — |

- **The logic was ported, not the reference.** spiderweb reads its spine factor and bleed from the pinned canonical engine (line 462). That reference is independent there, because the files it checks were typeset by another tool. Inside the renderer, the same constant would be self-reference again (drift RD2). So v1.8.2 takes EXPECTED from a separate table.
- A declared 5.5 × 8.5 now FAILs all three gates (exit 1) instead of passing by fiat: `dead_gates_evidence/declared_trim_55/`.
- **The port matches the original.** On the same files: 31/31 trim verdicts, 17/17 cover verdicts and deltas, and 7/7 image boxes within 1 pt. Johan's real r15 upload set PASSes on both engines with a cover delta of 0.0000 in (`dead_gates_evidence/PORT_FIDELITY_*.json`).
- **Kept:** v1.8.2 stamps its own `engine_sha256` into every PREFLIGHT (lines 157, 209 and 1274), as spiderweb v1.1 does at line 595. spiderweb_package.py is byte-identical, so its negation- and hold-aware decision parser is kept exactly as it was.

## 3. Test suites (separate numbers)

- **Unit:** `tests/test_gate_units_v182.py` 10/10 PASS. U08–U10 use planted defects plus positive controls.
- **End-to-end:** `tests/test_failclosed_e2e_v182.py` 15/15 PASS, using the real CLI and real Chromium. E12–E14 are single-defect builds, planted only through real engine inputs.
- **The authors' suites:** 11/11 and 9/9. Together with the two suites above, the unmutated baseline is **45/45 tests, 988 assertions.**

## 4. Java and EPUBCheck: the two NOT_EXECUTED gates

### 4.1 The tools (measured)

The tools come from the sister seat's download in `…\_BOOK_PRODUCTION_2026-12-10\WWW_20_EVIDENCE_BEFORE_CONFIDENCE\_work\tools`. There is no other Java on this machine.
- **Nothing was installed.** The tools were used in place, with the JRE's `bin` put first on PATH for our processes only.
- The tools folder's tree hash, `5c56e523…` (365 files), was identical before and after.

| Tool | Version (from its version flag) | sha256 | Provenance |
|---|---|---|---|
| `jdk-21.0.13.1+2-jre\bin\java.exe` | `openjdk version "21.0.13.1" 2026-11-17 LTS`, Temurin-21.0.13.1+2 (Eclipse Adoptium JRE) | `780196e053dbbcedd94682aa755d6af037a8fe844ae7e687f4ec10c109cbbcd0` | Byte-identical to its member in `temurin21-jre.zip`. That zip's sha256 `e15ee1e5…fc6c1` **equals Adoptium's official checksum** (api.adoptium.net). |
| `epubcheck-5.2.1\epubcheck.jar` | `EPUBCheck v5.2.1` | `11221853fa244592845210df9b6ce401f516aeae3775a3c086e29fbe41832837` | Byte-identical to its member in `epubcheck-5.2.1.zip` (sha256 `0532f629…`). That zip's size, 31,821,963 bytes, equals the official GitHub release asset. GitHub publishes no digest, so this is **size-matched, not digest-matched.** |

### 4.2 Both gates run on real EPUBs (measured)

The pipeline's own gate function `epubcheck()` (v1.8.2 line 592, behind both gates) was run on nine real EPUBs. **All 9 PASS at 0 fatal / 0 errors / 0 warnings / 0 infos, with no message at all.** They are:
- **AMC III's coverless upload EPUB `ef2c335d…`.** This reproduces 0/0/0 here, on the same 5.2.1.
- WWW_I's r15 and r12 Kindle EPUBs.
- The pipeline's own reader and traceability EPUBs.
- Four A4 package EPUBs.

On the same files, **spiderweb_package.py lines 518–519 FAIL** AMC III, both pipeline EPUBs and all four A4 EPUBs ("no cover image declared in the package"). They PASS WWW_I, whose cover is declared. Evidence: `dead_gates_evidence/epubcheck_real_3/`.

### 4.3 What EPUBCheck buys, and what it does NOT

- **It buys** EPUB 3 conformance: schema validity of the OPF, XHTML and nav documents, well-formed XML, manifest/spine consistency, broken internal links and fragments, and missing or undeclared resources. It also lets spiderweb.cmd mark Kindle READY at all: in RELEASE mode, UNAVAILABLE is never PASS (spiderweb_package.py lines 11 and 143).
- **It does NOT see a missing declared cover.** 5.2.1 passed AMC III's coverless EPUB at 0 fatal / 0 errors / 0 warnings, and that was re-measured here. **The check that catches it is spiderweb_package.py line 518, and it needs no Java.** That check remains the authoritative cover assertion regardless.
- It also does not see print geometry, Kindle rendering (Kindle Previewer's job) or content.

### 4.4 Control arm of the two gates: dev runs so far (NOT control-arm runs)

| Test | Result | Meaning |
|---|---|---|
| E16: reader-only defect (a cross-reference into a section the reader edition drops) | **PASS**: `epubcheck` FAILs, and only `epubcheck` | `epubcheck` can refuse through real input (dev run) |
| E15: traceability-only plant (`<bogus-element>` in a not-for-print section) | **FAIL**: exit 0, not 1 | The plant was **legal markup**: a hyphenated name is a valid HTML custom element. U11 called the gate directly and EPUBCheck gave `<bogus-element>` 0/0/0/0. This is case **(b), a mutation too weak.** It is not (c): EPUBCheck and the gate's parser agreed on 0 errors. Raw invocation: NOT TESTED. Replacement plant: NOT TESTED. |
| E12 / E13: trim and bleed fixtures | **FAIL**: the gate under test fired, and `epubcheck` + `epubcheck_traceability` also fired on the same fixture | The fixtures were never EPUBCheck-clean, because nothing ever looked. EPUBCheck's real messages: NOT TESTED. Fixture fix: NOT TESTED. |
| U11: unit test of `epubcheck()` | suite 10/11; U11 FAILs on the `<bogus-element>` plant | Same cause as E15. |

- **`epubcheck_traceability` has not yet been shown failing: NOT TESTED.**
- **The Java control-arm runs (CA_RUN_005/006): NOT TESTED.**
- No assertion has been loosened, and none will be.

### 4.5 Defect in the EPUBCheck gate itself (code read)

v1.8.2 line 599, unchanged from v1.8.1, labels every result `"tool": "EPUBCheck 5.1.0"`. That string is hard-coded, but 5.2.1 actually ran. It was not fixed here, because changing the file changes the pinned subject hash.

## 5. Engine defects (spiderweb_package.py v1.1, left byte-identical)

1. **Specialist gates `SG-###` are invisible. This is the largest hole.**
   - The open-gate reader collects only `\bRT-\d{3}\b` from a "WAITS FOR YOUR (GATE) DECISION(S) (…)" phrase (lines 256–260).
   - `check_founder_decision` returns **PASS** when that list is empty, with the detail "the metadata names no gate that waits for a founder decision" (line 271).
   - So a book whose only open gate is SG-### passes, and so does a book whose metadata words the phrase differently. **This is from reading the code; the behaviour probe is NOT TESTED.**
   - The Book IV seat counted 113 SG gates across 33 books. That figure was not re-counted here.
2. **SPECIALIST_GATES.csv is never read.** That file links the two namespaces: SG-03 → RT-010 and RT-536; SG-101 → RT-537; SG-102 → RT-538. Book IV's workaround (naming RT-198) covers one book only.
3. **"waive" is not accepted.** Only `clos(e|ed|es|ing)` counts (line 265). A written waiver in Johan's register vocabulary is refused: fail-closed, but wrong.
4. **A question reads as a close (measured, fail-open).** "Close RT-537? No." gives PASS; 5 of 5 variants were read as approvals (`dead_gates_evidence/FOUNDER_PARSER_QUESTION_FORM.json`).
5. The publish pipeline's own EPUBs declare no cover (measured, §4.2).

## 6. Which engine Johan should run

**For a real book, Johan should run `spiderweb.cmd` (spiderweb_package.py v1.1), never publish_pipeline v1.8.1, and until defect 5.1 is fixed he must check by hand that every SG-### gate of the book is also named as an RT-### row in its metadata.**

## 7. Originals

- 113 of 114 hashed files are byte-identical to the lists taken at 00:38:30Z.
- The exception is `books/WWW_I.json`. Another seat repointed it at 00:45:15Z, and its own backup hashes to my before-value `31e0cf21…`.
- The sister seat's tools are unchanged (§4.1).
- Nothing was installed, sent, uploaded, deleted or moved.

## 8. NOT TESTED / open

- EPUBCheck messages on the E12/E13 fixtures, the fixture fix, and how many expected-lists change.
- E15: the raw invocation, its exit code and stdout, and a replacement plant.
- Whether `epubcheck_traceability` can refuse at all.
- A Java control arm covering all 35 gates, and its determinism repeat.
- The SG-### fail-open probe.
- KDP odd-to-even page rounding (D1), which neither engine implements.
- The cover tolerance, which is proven at only 10 page counts.

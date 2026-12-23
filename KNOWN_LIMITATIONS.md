# KNOWN_LIMITATIONS.md -- r3 status block (the r2 text follows unchanged)

| item | r3 status (MEASURED unless marked) |
|---|---|
| DG-5.1 specialist gates invisible | CLOSED for the status-line reader (change set DG-5.1); DG-5.2 (the CSV is never read) OPEN |
| DG-5.4 question forms read as approvals | CLOSED (change set DG-5.4) |
| DG-5.4b 'closing' not recognised as negated | NEW, CLOSED (change set DG-5.4b) |
| RT01 SERIOUS-11 KeyError 'page_count_band' | CLOSED in the v1.8.2 engine (change set RT01-SERIOUS-11); the pinned v1.8.1 engine still has it: change set RT01-SERIOUS-11-v181 is written and NOT APPLIED |
| A06 PDF JavaScript action passes the PDF gates | OPEN (adversarial row DEFEATED) |
| A07 empty format list | OPEN (traceback, non-zero exit) |
| everything else in DEFECT_REGISTER.tsv | unchanged from r2 |

---
<!-- r2 text, as sealed -->

# KNOWN_LIMITATIONS.md -- SPIDERWEB (CLT10, r2)

Evidence words: MEASURED (this seat, 2026-12-12 unless dated), READ (a document says so), UNKNOWN. Every defect has a row, evidence and a reproduction in DEFECT_REGISTER.tsv.

1. **The build engine cannot render here.** playwright is neither installed nor declared in the zone (SPW-N01). The end-to-end suites score 4 PASS / 8 FAIL (12 tests, v1.8.1) and 4 PASS / 11 FAIL (15 tests, v1.8.2), every failure being 'PREFLIGHT.json missing or unparseable' (MEASURED). Nothing a real renderer would produce was produced or checked; the RT01 and adversarial work uses a stand-in renderer and made-up books.
2. **RT01 SERIOUS-11 is reproduced** in both build engines: when the page count sits on a band edge (150, 151, 150) the margin loop ends without a verdict and the build crashes with KeyError: 'page_count_band' (exit 1, no PREFLIGHT.json, seven unapproved files left, no quarantine marker). Whether a real book reaches that state is UNKNOWN (INFERRED possible at 150/151, 300/301, 500/501, 700/701 pages).
3. **The four Java suites refuse to load** without EPUBCHECK_JAR and java (exit 2, tests 0): a designed refusal (MEASURED). No Java run of any kind was made by this seat.
4. **Linux was only partly measured.** WSL Ubuntu-24.04 (Python 3.12.3) has no PyMuPDF, Pillow, pypdf or playwright and no pandoc or pdftotext: 16 PASS / 23 FAIL / 8 ERROR over the nine suites (MEASURED from a fresh extraction; the first archive's 18/21/8 is superseded, see ERRATA_TO_FIRST_SEAL.md). The RT01 suite is skipped and the adversarial battery cannot run there. The launcher spiderweb.cmd is Windows-only.
5. **The checker fails open** (MEASURED by the adversarial battery, and READ in the authors' notes): a gate written SG-### is invisible (A01); a question or an unanswered question reads as a close (A02a, A02b); 'but leave RT-537 open' reads as a close (A03, new); there is no PDF active-content gate (A06, new); the founder-decision file proves nothing about who wrote it (SWP-F04). The authors' own advice for a real book is to check by hand that every SG gate is also named as an RT row (READ, 00_DEAD_GATES_FIXED.md section 6).
6. **The checker does not judge truth.** Package 10's release note says the engine checks that a citation key resolves to a register row, not that the row is true (READ in place, paraphrased).
7. **The authors' control-arm evidence is not reproduced.** Their fixtures derive from the founder's book and stay out; the 30 package-verifier fixtures here are rebuilt from a made-up sample and give 30 of 30 (MEASURED); the authors' tally of 33 BITES / 0 DEAD / 2 NOT_EXECUTED (READ) is a different evidence base and was not re-derived.
8. **Single-machine, single-model-family evidence.** All counts come from one Windows host and one WSL image and were built and judged by the same model family: INDEPENDENTLY_VALIDATED is empty.
9. **Not run anywhere:** pip install and the browser download (network), any Java or EPUBCheck run, the release-database gates, any real render. Not re-run from a fresh extraction of r2 inside this document (a document cannot hold its own run): see CLT10_SPIDERWEB_STANDALONE_ENGINEERING_r2_EXTRACTION_RUN.txt beside the archive and PRODUCTS_BUILD_LOG.md.
10. **Paths in carried evidence.** About 100 carried files (the authors' harness scripts, instruments and evidence JSON) still name the zone path, /tmp/claude-0 or C:/Users/user; they are carried as evidence and are not part of the runnable set (SPW-N16). Only the nine test files and the launcher were repaired, in the release copy.
11. **Defaults.** spiderweb.cmd and the checker without --build-mode behave as RELEASE: a sample with no EPUBCheck therefore exits 3 (MEASURED).
12. **No licence, no version file;** PyMuPDF is dual-licensed AGPL or commercial (MEASURED from its metadata).
13. **Pins are unverified.** requirements.txt was pinned from folder names; no package was downloaded; the interpreter that ran the checker held pypdf 7.2.0, not 7.3.1.
14. **Transport gate.** Dry runs of the first archive: id SPIDERWEB is not in SYSTEM_ASSIGNMENTS.tsv (REFUSED, exit 26); with PUBLISHING_ENGINE or SPIDERWEB_EVIDENCE_MACHINE the verdict is RECEIVED_PROVISIONAL, exit 0 (receipts in TEST_RESULTS/TRANSPORT_GATE_DRY_RUNS_OF_FIRST_ARCHIVE). Which id the product should carry is the founder's decision.

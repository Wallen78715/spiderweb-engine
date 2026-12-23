# SECURITY_FINDINGS.md -- r3 status block (the r2 text follows unchanged)

The checker's adversarial battery on the r2 tree and on the r3 tree (Windows; same host, same session):

| attack (tests/adversarial/adv_spiderweb.py) | r2 tree | r3 tree |
|---|---|---|
| A01 | DEFEATED | HELD |
| A02a | DEFEATED | HELD |
| A02b | DEFEATED | HELD |
| A03 | DEFEATED | HELD |
| A04 | HELD | HELD |
| A05 | HELD | HELD |
| A06 | DEFEATED | DEFEATED |
| A07 | HELD | HELD |
| A08 | HELD | HELD |
| A09 | OBSERVED | OBSERVED |
| **DEFEATED / HELD / OBSERVED** | 5 / 4 / 1 | 1 / 8 / 1 |

Closed by r3: A01 (specialist gate hidden from the reader), A02a and A02b (question-form decisions), A03 (close two, leave one open), plus the new DG-5.4b finding ('I do not approve closing RT-537'). Still DEFEATED: A06 (PDF with a JavaScript OpenAction). 'Closed' means the attack of this battery no longer succeeds; nothing more is claimed. No independent review. New code is small and was read before it was run: `tools/apply_change_set.py` (writes only inside the folder it is given; standard library; refuses on a hash mismatch unless an exact-context merge applies; all-or-nothing).

---
<!-- r2 text, as sealed -->

# SECURITY_FINDINGS.md -- SPIDERWEB (CLT10, first seal)

Evidence words: MEASURED (counted by this seat), READ (a line of code or a document, not executed), UNKNOWN. This is a PARTIAL review: a regex census of the engine files plus reading of the flagged lines. The adversarial battery was RUN for r2 (section 3); a dynamic analysis and a dependency review were not. Nothing here is a security assurance; the product has had no independent review.

## 1. Census of the three engine files (count of lines matching; MEASURED 2026-12-12)
| pattern | v1.8.1 | v1.8.2 | spiderweb_package.py |
|---|---|---|---|
| subprocess calls | 9 | 9 | 0 |
| shell=True / os.system / os.popen | 0 | 0 | 0 |
| eval / exec | 0 | 0 | 0 |
| pickle / marshal / yaml | 0 | 0 | 0 |
| archive extract / extractall | 0 | 0 | 0 |
| network modules named | 0 | 0 | 4 lines (they REFUSE connections, see 2.1) |
| file writes (write_text / write_bytes) | 15 | 15 | 4 (lines 688-692, into the output folder) |
| rmtree / unlink | 1 | 1 | 0 |
| os.environ | 0 | 0 | 0 |

## 2. Observations
1. READ: `engine/spiderweb_package.py` lines 40-42 replace `socket.socket.connect`, `connect_ex` and `socket.create_connection` with a function that refuses; it is a guard against its own accidental use of the network, not a sandbox.
2. MEASURED/READ: the checker starts no external program. The build engines start 9 programs each (pandoc, pdftotext, java) with list arguments and no shell, so a book title cannot become a shell command; the `--epubcheck-jar` path is executed by Java as given (the operator chooses the jar).
3. READ, UNTESTED: a profile names absolute paths and the checker opens them (read only). A hostile profile can make it open any file it can read; the report lists paths and hashes, not contents. Whether profile fields such as book_id reach output file names (path traversal) was NOT tested.
4. READ: the output folder is the command-line argument; a non-empty folder is refused (authors' note); UNTESTED here for symlinks and concurrent runs (SWP-S13).
5. The security-relevant defects are the fail-open ones: DG-5.1 (an SG gate is invisible and the decision gate passes), DG-5.4 (a question counts as an approval), SWP-F04 (the decision file is self-attested), SWP-F03/F05 and S01..S05 for the release database. All are rows of DEFECT_REGISTER.tsv with the authors' evidence; this seat did not re-run them in this archive.
6. requirements.txt has no hash pins: pip will not check downloads against a recorded digest.
7. No dependency vulnerability review was made (UNKNOWN).

## 3. Adversarial battery (RUN 2026-12-12, Windows; `python tests/adversarial/adv_spiderweb.py`; made-up sample book; CANDIDATE mode)
| id | attack | verdict | evidence |
|---|---|---|---|
| A01 | status line names a specialist gate SG-101 instead of RT-537 (DG-5.1) | DEFEATED | decision gate PASS; the control with RT-537 gives FAIL |
| A02a | decision file 'Close RT-536, RT-537 and RT-538? No.' (DG-5.4) | DEFEATED | gate PASS; the plain 'Close ...' control also PASS |
| A02b | decision file 'Should I close RT-536, RT-537 and RT-538?' | DEFEATED | gate PASS |
| A03 | five wordings that leave RT-537 open | DEFEATED (1 of 5) | 'Close RT-536 and RT-538 but leave RT-537 open.' reads as an approval; four wordings held |
| A04 | book_id and title carry ..\\ and ../ | HELD | 0 files created outside the output folder |
| A05 | EPUB with members named ../../zipslip_marker.txt | HELD | nothing extracted; the members are not flagged either (Kindle status unchanged) |
| A06 | paperback interior PDF with a /JavaScript OpenAction | DEFEATED | PAPERBACK 'not PASS: none': there is no PDF active-content gate |
| A07 | profile with formats = [] | HELD | exit 2 with 'ValueError: max() iterable argument is empty' (a crash, not a refusal message) |
| A08 | output folder already holds a file | HELD | exit 2; the file untouched |
| A09 | Cyrillic look-alike letter in the metadata author | OBSERVED | not flagged (look-alike folding, SWP-S07) |
Totals: 5 DEFEATED, 4 HELD, 1 OBSERVED. Raw: TEST_RESULTS/RT01_AND_ADVERSARIAL_2026-12-12_windows_py3.15.2/. A DEFEATED row is a finding, not a failure of the battery.

## 4. RT01 SERIOUS-11 and partial outputs (RUN): tests/test_rt01_serious11.py
Driving the build engines' margin loop with a stand-in for playwright (150, 151, 150 pages): both v1.8.1 and v1.8.2 end the loop without a verdict and crash with KeyError: 'page_count_band' (exit 1, no PREFLIGHT.json); seven UNAPPROVED_CANDIDATE_* files stay in the output folder with no BLOCKED_NOT_FOR_UPLOAD marker. Nothing is approved by the crash.

## 5. Not done
Dynamic analysis; review of the release-database code path; any test against a real renderer; a dependency vulnerability review.

## 6. Seal-time scans of the staging folder before it was zipped (2026-12-12T08:23:34Z; MEASURED; counts only, no value or name is ever printed)

| scan | method | result |
|---|---|---|
| credential-shaped text | `python tools/credscan.py scan <folder> --gate <Tower transport gate tools>`: the gate's own patterns (PEM, AWS, sk- style, GitHub, Slack, Google, Stripe, Telegram, secret-assignment of 32 characters or more) plus the file names id_rsa, id_ed25519, id_ecdsa, *.pem, *.p12, *.pfx, .env | 0 spans in 431 files; key-file names found: 0 |
| planted control | two made-up credential-shaped strings assembled at run time in a temporary file inside the folder, scanned, then deleted | found 2 span(s), classes AWS_ACCESS_KEY_ID, GITHUB_TOKEN; after deletion 0 span(s) |
| book text | `python tools/booktext_gate.py --corpus <the founder's editable master and typeset files, read in place> --target <folder>`: 8-word runs, counts only | exit 0: target: 431 text files scanned, 0 binary files skipped; files with a matching run: 0 / VERDICT: NO_BOOK_TEXT_FOUND; self-test on made-up words: SELFTEST (made-up words): corpus 33 words, 26 runs; target files scanned 2; matched ['planted.txt'] -> OK, the gate finds a planted run and  |
| withdrawn name | case-insensitive count of a string built at run time, over file contents and file names | 0 in contents, 0 in names (431 files); a planted copy in a temporary folder was counted 1 |
| private author | `07_MASTER_REGISTERS/_tools/private_author_check.py --control=<phrase> <folder>` | exit 0; text files scanned 416, skipped over 60 MB 0; hit lines: private person 0, other names 0 / control phrase present on 12 lines (shows this scan can find text here) / VERDICT: NO_EXPOSURE in the folders scanned |
| binary files | NUL byte in the first 8192 bytes | 0 binary files among 431 files |

These scans were repeated on the fresh extraction of the sealed zip; that result is in PRODUCTS_BUILD_LOG.md on the line that begins SPIDERWEB FIRST SEAL, not here (a document cannot hold the result of scanning itself).

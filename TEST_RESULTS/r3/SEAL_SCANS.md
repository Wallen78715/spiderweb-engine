# SEAL_SCANS.md -- scans run on this folder immediately before the zip was made (2026-12-12T15:13:33Z)

- credential sweep (`tools/credscan.py scan`, gate patterns from the transport gate): **0 spans** in 808 files
- planted control (two made-up credential-shaped strings, written at run time, removed after the scan): found 2 span(s), classes AWS_ACCESS_KEY_ID, GITHUB_TOKEN; after removal 0
- key-like file names (id_rsa, .pem, .p12, .pfx, .env): 0
- withdrawn-workshop name, built at run time from two halves so this file does not contain it: 0 in content, 0 in file names; control line in a temporary folder: counted 1
- private-author check (`private_author_check.py --control=synthetic sample book`): exit 0; C:/Users/user/Downloads/_STANDALONE_PRODUCTS_2026-12-11/CLT10_SPIDERWEB_STANDALONE_ENGINEERING_r3b / text files scanned 786, skipped over 60 MB 0; hit lines: private person 0, other names 0 / control phrase present on 14 lines (shows this scan can find text here) / VERDICT: NO_EXPOSURE in the folders scanned
- book-text gate (`booktext_gate.py`, 8-word runs against the founder's editable master and typeset files, read in place): exit 0; target: 807 text files scanned, 0 binary files skipped; files with a matching run: 0 / VERDICT: NO_BOOK_TEXT_FOUND; selftest exit 0
- binary files (NUL in the first 8 KB): 0, 0 bytes
- words checked: password, secret, api_key, sk-, ghp_, BEGIN PRIVATE KEY appear only as names inside the scanner and its documentation, not as values (credscan counts spans that look like values).

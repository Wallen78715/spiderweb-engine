# PREFLIGHT REPORT — UNAPPROVED CANDIDATE — Synthetic Control Manuscript

Built 2026-12-11T01:34:20Z (SWF-005 publish_pipeline v1.8.1, build mode **CANDIDATE**); candidate sha256 `789472cde3313a2c39831cbead862d843c592f6d7a1568963533bded1d144e3c`; overall **CANDIDATE — NOT FOR RELEASE: PARTIAL — CANDIDATE WITH 1 RELEASE BLOCKER(S) FLAGGED** (UNAVAILABLE is never PASS).

> **RELEASE BLOCKERS FLAGGED (1): production_artifacts.** Allowed only because this is a CANDIDATE build; a RELEASE-mode build FAILs on them. production_artifacts: 13 hit(s), e.g. 'Blueprint ID' | 'WORKING TITLE' | 'AI-DRAFTED' | 'UNAPPROVED'

| Check | Result | Measured detail |
| --- | --- | --- |
| author_identity | PASS | {"author": "Fixture Author", "subtitle": "", "problems": [], "detail": "author/subtitle present, not PLACEHOLDER, and equal to the identity table when one is given"} |
| candidate_identity_manifest | PASS | {"manifest": "C:\\Users\\user\\Downloads\\_SPIDERWEB_ENGINE_2026-12-10\\control_arm\\fixtures\\B_PASS\\pipe_fx_manifest.json", "manifest_sha256": "789472cde3313a2c39831cbead862d843c592f6d7a1568963533bded1d144e3c", "candidate_version": "v1", "editorial_status": "SYNTHETIC TEST FIXTURE (not a book)", |
| working_title_guard | PASS | {"detail": "non-frozen working title; path outside the frozen folder"} |
| human_check_markers_visible | PASS | {"count": 0, "examples": [], "detail": "Factory/Agent-B markers that must be resolved by a human before typesetting; left visible on purpose (never silently removed)"} |
| epub3_nav_document | PASS | {"package_version": "3.0", "nav_documents": ["EPUB/nav.xhtml"], "mimetype": "application/epub+zip", "files": 21} |
| epubcheck | UNAVAILABLE | {"detail": "epubcheck jar or java not available"} |
| kindle_previewer | UNAVAILABLE | {"detail": "Kindle Previewer not available in this environment; manual step before any upload"} |
| page_count_band | PASS | {"pages": 132, "band": "24-150", "inside_margin_in": 0.375, "outside_margin_in": 0.375, "top_bottom_in": 0.75, "attempts": 2} |
| trim_size | PASS | {"detail": "first pages [(432.0, 648.0), (432.0, 648.0), (432.0, 648.0)] pt (6x9 in = 432x648 pt)"} |
| fonts_embedded | PASS | {"fonts": ["/AAAAAA+Georgia-Bold", "/BAAAAA+Georgia"], "not_embedded": [], "type3_glyph_procedure_fonts": []} |
| reader_text_clean | PASS | {"measured": {"epub": {"keys": [], "key_count": 0, "markers": 0, "comment_text": 0}, "pdf": {"keys": [], "key_count": 0, "markers": 0, "comment_text": 0}}, "detail": "patterns: citation keys (C##.##-##, SUB-##-###, L##-##, P##-S##/TOOL), NEW/REVISED/INTEGRATED v0.x markers, HTML comments"} |
| reader_numbering | PASS | {"counts_by_layer": {"S": {"N1": 0, "N2": 0, "N3": 0, "N4": 0, "R1": 0, "R2": 0}, "R": {"N1": 0, "N2": 0, "N3": 0, "N4": 0, "R1": 0, "R2": 0}, "E": {"N1": 0, "N2": 0, "N3": 0, "N4": 0, "R1": 0, "R2": 0}, "E-nav": {"N1": 0, "N2": 0, "N3": 0, "N4": 0, "R1": 0, "R2": 0}, "P": {"N1": 0, "N2": 0, "N3": 0 |
| series_numbering | PASS | {"counts_by_layer": {"S": {"R1": 0, "R2": 0, "R3": 0}, "E": {"R1": 0, "R2": 0, "R3": 0}, "P": {"R1": 0, "R2": 0, "R3": 0}}, "hits": [], "hit_total": 0, "rules_from": "out/B3/scripts/check_series_numbering.py sha256 2cf0af1c…5109 (rules R1-R3, TITLES_UNPUBLISHED = AMC-DOC1 v0.2 §4)", "detail": "R1 'B |
| production_residue | PASS | {"build_mode": "CANDIDATE", "counts_by_layer": {"R": {"production_note": 0, "hc_id": 0, "unverified_marker": 0, "human_check_marker": 0, "working_copy_header": 0}, "E": {"production_note": 0, "hc_id": 0, "unverified_marker": 0, "human_check_marker": 0, "working_copy_header": 0}, "P": {"production_no |
| disclaimer_drafting_notes | PASS | {"build_mode": "CANDIDATE", "legal_sections_found": [], "counts_by_layer": {"E": {"bracket_placeholder": 0, "blueprint_id": 0, "file_name": 0, "decision_id": 0}, "P": {"bracket_placeholder": 0, "blueprint_id": 0, "file_name": 0, "decision_id": 0}}, "hits_in_legal_notices": 0, "hits": [], "hit_total" |
| leftover_bracket_keys | PASS | {"counts_by_layer": {"R": 0, "E": 0, "P": 0}, "hits": [], "hit_total": 0, "detail": "any bracketed key-like token ([R1], [C12.08-01], [B05-12], [L09-01] …) left in the rendered output; FAIL gate in every build mode"} |
| figure_assets | PASS | {"build_mode": "CANDIDATE", "captions": 0, "captions_without_image": 0, "missing": [], "epub_images": [], "detail": "every 'Figure N —' caption must have its image (markdown image or <img>) within 3 lines; RELEASE -> FAIL, CANDIDATE -> FLAG"} |
| internal_identifiers_body | PASS | {"build_mode": "CANDIDATE", "counts_by_layer": {"E": {"decision_id": 0, "programme_id": 0, "internal_file_name": 0}, "P": {"decision_id": 0, "programme_id": 0, "internal_file_name": 0}}, "hits": [], "hit_total": 0, "detail": "decision IDs, SWF programme IDs and internal file names in the rendered bo |
| reader_notes_quality | NOTE | {"notes_total": 24, "completed_from_candidate_references": [], "possibly_truncated_register_text": [], "notes_reading_hypothetical": [], "removed_without_note": 0, "detail": "note text = register cited_source_as_written; inherited register rows cut at ~160 chars are completed from the candidate's ow |
| epubcheck_traceability | UNAVAILABLE | {"detail": "epubcheck jar or java not available"} |
| single_pages_no_bleed | PASS | {"detail": "one page per PDF page at trim size; no bleed (no bleeding images)"} |
| hardcover_page_range_75_550 | PASS | {"pages": 132} |
| spine_text_allowed_ge_79 | PASS | {"pages": 132, "detail": "spine text omitted when below 79 pages"} |
| cover_geometry | PASS | {"measured_pt": [910.07996, 666.0], "expected_pt": [909.8856, 666.0]} |
| cover_page_size_rounding | NOTE | {"measured_pt": [910.07996, 666.0], "formula_pt": [909.8856, 666.0], "delta_pt": [0.1944, 0.0], "delta_in": [0.0027, 0.0], "cause": "Chromium's print path quantises the paper size: the measured width 910.0800 pt = 3792.00/300 in, i.e. a whole 1/300-inch device unit, after an apparent whole-point rou |
| series_position_guard | PASS | {"hits": {"title": [], "cover_html": [], "title_page_html": [], "opf_series_markup": [], "candidate_header_block": []}, "detail": "no Book/Volume N in title, cover or title page; no 'Book N of' in the candidate's header block (first 60 lines, printed on the interior); no belongs-to-collection/group- |
| reader_facing_book_n_mentions | NOTE | {"count": 0, "distinct": {}, "detail": "blueprint identity per the ruling (e.g. Book 12 = blueprint AMC-B12); where reader-facing text means a RELEASE position the Founder decides the wording; the pipeline never renumbers"} |
| cover_dpi_cmyk | UNAVAILABLE | {"detail": "vector/text cover rendered by Chromium (RGB); KDP's 300 DPI / CMYK image rule is checkable only on raster artwork, none is embedded"} |
| kindle_cover_image | PASS | {"format": "JPEG", "mode": "RGB", "size": [1600, 2560], "detail": "KDP e-book cover ideal 1600 x 2560 px, JPEG, RGB (KDP spec snapshot 2026-11-05)"} |
| production_artifacts | FLAG | {"build_mode": "CANDIDATE", "by_category": {"blueprint_id": 1, "draft_or_editorial_label": 8, "internal_source_claim_or_decision_id": 3, "placeholder_text": 1}, "by_output": {"interior_pdf": 7, "cover_pdf": 6}, "hit_total": 13, "hits": [{"where": "interior_pdf", "category": "blueprint_id", "match":  |
| active_content | PASS | {"hits": [], "hit_total": 0, "detail": "no script, event handler, embedded object or script URL in any EPUB document (both modes)"} |
| manuscript_version | NOTE | {"detail": "NOT MEASURED: no --release-db given"} |
| rights_clearance | NOTE | {"detail": "NOT MEASURED: no --release-db given"} |
| cover_asset_approval | NOTE | {"detail": "NOT MEASURED: no --release-db given"} |
| human_review_signatures | NOTE | {"detail": "NOT MEASURED: no --release-db given"} |
| no_placeholder_author | PASS | {"hits": [], "detail": "regex PLACEHOLDER\\s+AUTHOR (case-insensitive) over every produced file (text, EPUB members, PDF text)"} |

| Output | sha256 | Detail |
| --- | --- | --- |
| reader_edition_source_md | a2cd017f7b79fd25eb73ebea175dc070e886f69c21b422530bafe72ba48eabd7 | {"note": "derived render input (not a manuscript version); bound to candidate_sha256"} |
| epub | 598d9beaee7b223218bdb83e79227ea627a04e010690c73849d5286350a2b609 | {"bytes": 58523, "format": "EPUB3 (pandoc 3.1.3, nav document)", "kdp_epub_version_requirement": "NOT STATED on the KDP pages read 2026-11-05"} |
| interior_pdf | 8ed0780344a072226f9fa766ce3965246042e39fc7cc0d69c51c46bf4045ce9b | {"bytes": 574371, "pages": 132, "page_size_pt": [432.0, 648.0]} |
| traceability_epub | 0c023a2db358206080e707cc2566b4a7f7c591df51568f10bc1ffc089ced01f2 | {"bytes": 56205, "note": "editorial traceability only; never for upload"} |
| traceability_interior_pdf | 3e3a5f3c364b8a772e330588ae9bd1d4b4653ca2d3405afe9ee4189dbe11f61b | {"bytes": 560869, "pages": 128, "note": "editorial traceability only; never for upload"} |
| paperback_cover_pdf | ef75b60ad17ad600ca396ecc6bc4e9c9b9d7b45855611e9df4bfb3737cf608a3 | {"bytes": 47402, "pages_in_file": 1, "size_pt": [910.07996, 666.0], "spine_in": 0.3873, "width_in": 12.6373, "height_in": 9.25, "formula": "0.125 + 6 + 132 x 0.002252 + 6 + 0.125; height 0.125 + 9 + 0.125", "bound_to_interior_sha256": "8ed0780344a072226f9fa766ce3965246042e39fc7cc0d69c51c46bf4045ce9b |
| hardcover_cover_pdf | UNAVAILABLE | {"result": "UNAVAILABLE", "detail": "hardcover spine factor NOT STATED on the KDP pages read 2026-11-05; use KDP's cover calculator/template; not produced"} |
| kdp_upload_checklist_md | 6ed39cbfff7b71b2c2b1f908b6ce67fdf4101fadce0e93db0d005c76982df701 | {} |
| metadata_json | c77c27b331848a35358741f10dae505de7a30ebb20d42769e3b059164a34140e | {} |
| kindle_cover_jpg | e0f3fd7bb7c47e690aba1d554ec19e981c638ff502ff38dd5b3e07543c197ded | {"source": "C:\\Users\\user\\Downloads\\_SPIDERWEB_ENGINE_2026-12-10\\control_arm\\fixtures\\covers\\pipe_fx_kindle_cover_1600x2560.jpg", "source_sha256": "e0f3fd7bb7c47e690aba1d554ec19e981c638ff502ff38dd5b3e07543c197ded", "format": "JPEG", "mode": "RGB", "size": [1600, 2560], "status": "UNAPPROVED |

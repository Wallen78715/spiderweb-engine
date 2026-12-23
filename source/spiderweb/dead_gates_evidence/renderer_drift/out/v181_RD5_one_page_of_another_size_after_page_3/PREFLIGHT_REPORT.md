# PREFLIGHT REPORT — UNAPPROVED CANDIDATE — Synthetic Control Manuscript

Built 2026-12-11T01:35:56Z (SWF-005 publish_pipeline v1.8.1, build mode **CANDIDATE**); candidate sha256 `ab1bed21bd770e85d20d2e3f6eafc98d13695690c7c199a1a9412044530f2475`; overall **CANDIDATE — NOT FOR RELEASE: PARTIAL — CANDIDATE WITH 1 RELEASE BLOCKER(S) FLAGGED** (UNAVAILABLE is never PASS).

> **RELEASE BLOCKERS FLAGGED (1): production_artifacts.** Allowed only because this is a CANDIDATE build; a RELEASE-mode build FAILs on them. production_artifacts: 13 hit(s), e.g. 'Blueprint ID' | 'WORKING TITLE' | 'AI-DRAFTED' | 'UNAPPROVED'

| Check | Result | Measured detail |
| --- | --- | --- |
| author_identity | PASS | {"author": "Fixture Author", "subtitle": "", "problems": [], "detail": "author/subtitle present, not PLACEHOLDER, and equal to the identity table when one is given"} |
| working_title_guard | PASS | {"detail": "non-frozen working title; path outside the frozen folder"} |
| human_check_markers_visible | PASS | {"count": 0, "examples": [], "detail": "Factory/Agent-B markers that must be resolved by a human before typesetting; left visible on purpose (never silently removed)"} |
| epub3_nav_document | PASS | {"package_version": "3.0", "nav_documents": ["EPUB/nav.xhtml"], "mimetype": "application/epub+zip", "files": 21} |
| epubcheck | UNAVAILABLE | {"detail": "epubcheck jar or java not available"} |
| kindle_previewer | UNAVAILABLE | {"detail": "Kindle Previewer not available in this environment; manual step before any upload"} |
| page_count_band | PASS | {"pages": 133, "band": "24-150", "inside_margin_in": 0.375, "outside_margin_in": 0.375, "top_bottom_in": 0.75, "attempts": 2} |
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
| hardcover_page_range_75_550 | PASS | {"pages": 133} |
| spine_text_allowed_ge_79 | PASS | {"pages": 133, "detail": "spine text omitted when below 79 pages"} |
| cover_geometry | PASS | {"measured_pt": [904.07996, 666.0], "expected_pt": [903.564, 666.0]} |
| cover_page_size_rounding | NOTE | {"measured_pt": [904.07996, 666.0], "formula_pt": [903.564, 666.0], "delta_pt": [0.516, 0.0], "delta_in": [0.00717, 0.0], "cause": "Chromium's print path quantises the paper size: the measured width 904.0800 pt = 3767.00/300 in, i.e. a whole 1/300-inch device unit, after an apparent whole-point roun |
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
| reader_edition_source_md | 68601e3ded23223ad66cae1aa5dd59b7f4b0d5cd04c8c7ab2de9e001e0428a82 | {"note": "derived render input (not a manuscript version); bound to candidate_sha256"} |
| epub | 27dd50871f4bdb6300e872aa54b63111f4b299688b7a3560f7f28d0ffb7d8b76 | {"bytes": 58651, "format": "EPUB3 (pandoc 3.1.3, nav document)", "kdp_epub_version_requirement": "NOT STATED on the KDP pages read 2026-11-05"} |
| interior_pdf | 62d5a844bd25c140ee8baefa926d7b5520c2a5e55672a283a0f4f385c50666f4 | {"bytes": 574853, "pages": 133, "page_size_pt": [432.0, 648.0]} |
| traceability_epub | eeba5d840e8e1ae04f8072dd0bd42625f975f8f556dbce9538ee0daa9e606a54 | {"bytes": 56349, "note": "editorial traceability only; never for upload"} |
| traceability_interior_pdf | bfff70d7c9205e1e6a1029561918a6873b3f59b1526be0c83a6461b1c9fd5eb8 | {"bytes": 562090, "pages": 130, "note": "editorial traceability only; never for upload"} |
| paperback_cover_pdf | 94083c50359ba33246bb68df869a47da0dfa0aede4756fd6b68bab449cecdda9 | {"bytes": 47344, "pages_in_file": 1, "size_pt": [904.07996, 666.0], "spine_in": 0.2995, "width_in": 12.5495, "height_in": 9.25, "formula": "0.125 + 6 + 133 x 0.002252 + 6 + 0.125; height 0.125 + 9 + 0.125", "bound_to_interior_sha256": "62d5a844bd25c140ee8baefa926d7b5520c2a5e55672a283a0f4f385c50666f4 |
| hardcover_cover_pdf | UNAVAILABLE | {"result": "UNAVAILABLE", "detail": "hardcover spine factor NOT STATED on the KDP pages read 2026-11-05; use KDP's cover calculator/template; not produced"} |
| kdp_upload_checklist_md | beec3c664bd32f9df6e2d2a0562f1876cd58f10dcb177c1d3c08eb79e26e0711 | {} |
| metadata_json | 07e26773f0a2fcab929c90a0e436af7d056cfbd4b96e107217fc0db2c041fb5e | {} |
| kindle_cover_jpg | e0f3fd7bb7c47e690aba1d554ec19e981c638ff502ff38dd5b3e07543c197ded | {"source": "C:\\Users\\user\\Downloads\\_SPIDERWEB_ENGINE_2026-12-10\\control_arm\\fixtures\\covers\\pipe_fx_kindle_cover_1600x2560.jpg", "source_sha256": "e0f3fd7bb7c47e690aba1d554ec19e981c638ff502ff38dd5b3e07543c197ded", "format": "JPEG", "mode": "RGB", "size": [1600, 2560], "status": "UNAPPROVED |

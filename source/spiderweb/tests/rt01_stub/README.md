# rt01_stub

A stand-in for `playwright.sync_api` (it renders nothing). `page.pdf()` writes a PyMuPDF PDF whose page count is scripted by `SPW_STUB_PAGES` (default 150,151,150) and which carries the visible words of the html. It exists only so that `tests/test_rt01_serious11.py` can drive the build engine's three-attempt margin loop without a browser. It is NOT evidence about layout and must never be put on PYTHONPATH for a real build.

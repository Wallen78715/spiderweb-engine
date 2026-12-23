"""Stand-in for playwright.sync_api, used ONLY by tests/test_rt01_serious11.py. It renders nothing: render_pdf() calls page.pdf(), and this
writes a PDF made with PyMuPDF whose PAGE COUNT is scripted (SPW_STUB_PAGES, e.g. 150,151,150 for the first, second and third call) and whose pages carry
the visible words of the html. It lets the build engine's margin loop be driven without a browser. Never use it to judge a layout."""
import os, re
_calls = {"n": 0}
SCRIPT = [int(x) for x in os.environ.get("SPW_STUB_PAGES", "150,151,150").split(",") if x.strip()]
DEFAULT_PAGES = int(os.environ.get("SPW_STUB_DEFAULT_PAGES", "160"))
LOG = os.environ.get("SPW_STUB_LOG", "")


def _pt(v, default):
    m = re.match(r"^\s*([0-9.]+)\s*(in|pt|px|mm|cm)?\s*$", str(v or ""))
    if not m:
        return default
    x = float(m.group(1))
    return x * {"in": 72.0, "pt": 1.0, "px": 0.75, "mm": 72 / 25.4, "cm": 72 / 2.54}[m.group(2) or "in"]


class _Page:
    _html = ""

    def set_content(self, html, **k):
        self._html = html

    def pdf(self, path=None, width="6in", height="9in", **k):
        import pymupdf
        _calls["n"] += 1
        n = _calls["n"]
        w, h = _pt(width, 432.0), _pt(height, 648.0)
        interior = abs(w - 432.0) < 1 and abs(h - 648.0) < 1
        pages = SCRIPT[n - 1] if n <= len(SCRIPT) else (DEFAULT_PAGES if interior else 1)
        body = re.sub(r"(?is)<(style|script)[^>]*>.*?</\1>", " ", self._html)
        words = re.sub(r"<[^>]+>", " ", body).split()
        per = max(1, len(words) // max(1, pages))
        doc = pymupdf.open()
        for i in range(pages):
            pg = doc.new_page(width=w, height=h)
            chunk = " ".join(words[i * per:(i + 1) * per])
            if chunk:
                pg.insert_textbox(pymupdf.Rect(36, 36, w - 36, h - 36), chunk, fontsize=5, fontname="helv")
        doc.save(str(path))
        doc.close()
        if LOG:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write("call %d pages=%d size_pt=%.1fx%.1f interior=%s\n" % (n, pages, w, h, interior))


class _Browser:
    def new_page(self, *a, **k):
        return _Page()

    def close(self):
        pass


class _Chromium:
    def launch(self, *a, **k):
        return _Browser()


class _P:
    chromium = _Chromium()


class sync_playwright:
    def __enter__(self):
        return _P()

    def __exit__(self, *a):
        return False

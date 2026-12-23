#!/bin/sh
echo "uname: $(uname -a)"
echo "python3: $(python3 --version 2>&1)"
for m in pypdf PIL fitz playwright; do python3 -c "import $m; print('$m OK', getattr($m,'__version__',''))" 2>&1 | tail -1; done
echo "java: $(command -v java) $(java -version 2>&1 | head -1)"
echo "pandoc: $(command -v pandoc) $(pandoc --version 2>/dev/null | head -1)"
echo "pdftotext: $(command -v pdftotext) $(pdftotext -v 2>&1 | head -1)"
echo "unzip: $(command -v unzip)  sha256sum: $(sha256sum --version | head -1)"
ls /root 2>/dev/null | head; ls -d /root/cm_* /root/*venv* 2>/dev/null

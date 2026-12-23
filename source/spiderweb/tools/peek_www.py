
import fitz, zipfile, re, json
W=r"C:\Users\user\Downloads\_SPIDERWEB_ENGINE_2026-12-10\inputs\WWW_I_phone_mirror"
d=fitz.open(W+r"\WWW_I_PAPERBACK_INTERIOR.pdf")
print("pages",d.page_count,"meta",d.metadata)
toc=d.get_toc(); print("toc entries",len(toc)); [print("  ",t) for t in toc[:40]]
for i in [0,1,2,3,4,5,6,7,8,9,10,11,12]:
    t=d[i].get_text("text").strip().replace("\n"," | ")
    print(i+1, d[i].rect, repr(t[:160]))
z=zipfile.ZipFile(W+r"\WWW_I_KINDLE_MANUSCRIPT.epub")
print([ (n, z.getinfo(n).compress_type) for n in z.namelist()[:30]])
nav=[n for n in z.namelist() if b'epub:type="toc"' in z.read(n)]
print("nav",nav)
if nav:
    s=z.read(nav[0]).decode("utf-8","replace")
    print(re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",s))[:2500])
c=fitz.open(W+r"\WWW_I_PAPERBACK_COVER.pdf"); p=c[0]; print("cover",c.page_count,p.rect, p.rect.width/72, p.rect.height/72, p.trimbox, p.bleedbox)
for im in p.get_image_info(xrefs=True): print("  img",im["width"],im["height"],im["bbox"], round(im["width"]/((im["bbox"][2]-im["bbox"][0])/72),1))
h=fitz.open(W+r"\WWW_I_HARDCOVER_COVER.pdf"); p=h[0]; print("hc cover",h.page_count,p.rect.width/72,p.rect.height/72)
for im in p.get_image_info(xrefs=True): print("  img",im["width"],im["height"],im["bbox"], round(im["width"]/((im["bbox"][2]-im["bbox"][0])/72),1))

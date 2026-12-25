import sys
try: from pypdf import PdfReader, PdfWriter
except ImportError: from PyPDF2 import PdfReader, PdfWriter
w=PdfWriter(clone_from=sys.argv[2]); c=PdfReader(sys.argv[3]).pages[0]
from pypdf.generic import NameObject, ArrayObject
p=w.pages[0]; g=c.clone(w)
for k in ('/Contents','/Resources','/MediaBox'): p[NameObject(k)]=g.raw_get(k)
for k in ('/CropBox','/TrimBox','/BleedBox'):
    if k in p: del p[k]
if '/Annots' in p: p[NameObject('/Annots')]=ArrayObject()
w.compress_identical_objects(remove_unreferenced=True)
w.write(sys.argv[1])
r=PdfReader(sys.argv[1]); print(len(r.pages),'pages', sum(len(q.get('/Annots') or []) for q in r.pages),'liens', r.metadata)

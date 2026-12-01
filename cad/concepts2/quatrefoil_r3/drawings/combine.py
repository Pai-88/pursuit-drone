# Combine the six sheets, in sheet order, into one PDF.
import os, sys
from pypdf import PdfWriter
HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["dwg_r3_frame", "dwg_r3_cap", "dwg_r4_tray", "dwg_r3_camera_adapter", "dwg_r3_tail_pin", "dwg_r3_xiao_retainer"]
w = PdfWriter()
for n in ORDER:
    w.append(os.path.join(HERE, n + ".pdf"))
w.add_metadata({"/Title": "PURSUIT-1 Quatrefoil body, printed parts, sheets 1 to 6", "/Author": "Paing"})
out = os.path.join(HERE, "dwg_quatrefoil_set.pdf"); w.write(out); print(out, len(w.pages), "pages")

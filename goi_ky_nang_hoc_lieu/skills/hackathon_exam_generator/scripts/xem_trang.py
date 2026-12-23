# Ghép các trang PDF thành một ảnh để xem nhanh: python xem_trang.py file.pdf anh_ra.png [dpi]
import glob
import os
import subprocess
import sys
import tempfile

from PIL import Image

pdf, ra = sys.argv[1], sys.argv[2]
dpi = sys.argv[3] if len(sys.argv) > 3 else "60"
d = tempfile.mkdtemp()
subprocess.run(["pdftoppm", "-r", dpi, "-png", pdf, os.path.join(d, "p")], check=True)
ims = [Image.open(f) for f in sorted(glob.glob(os.path.join(d, "p-*.png")))]
w, h = ims[0].size
cot = 3
out = Image.new("RGB", (w * cot, h * ((len(ims) + cot - 1) // cot)), "white")
for k, im in enumerate(ims):
    out.paste(im, ((k % cot) * w, (k // cot) * h))
out.save(ra)
print(len(ims), "trang ->", ra)

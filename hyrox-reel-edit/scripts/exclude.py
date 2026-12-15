#!/usr/bin/env python3
"""Drop the clips listed in a job's "files not to use" document from the raw listing.

usage: exclude.py <listing.tsv | raw_dir> <exclusion file> [more exclusion files...] [-o usable.tsv]

  listing.tsv   output of lsdrive.py (type<TAB>id<TAB>path) or any "id<TAB>name" TSV
  raw_dir       or a folder of already-downloaded clips
  exclusion     .pdf (text, or scanned -> OCR), .txt/.md/.csv, or an image (.png/.jpg -> OCR)

A clip is excluded when its file name (without extension) appears in the exclusion text, or
when its clip number (e.g. 0021C677 -> 677, or C677) appears there as a whole word.
Prints the excluded clips, any names in the document that matched no clip (check them by
hand), and writes the usable videos as "id<TAB>name" (default usable.tsv).
"""
import os, re, subprocess, sys, tempfile, glob

VIDEO_EXT = (".mp4", ".mov", ".mxf", ".m4v", ".avi", ".mts")


def text_of(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
        if len(t.strip()) > 20:
            return t
        with tempfile.TemporaryDirectory() as d:  # scanned PDF -> OCR each page
            subprocess.run(["pdftoppm", "-r", "200", "-png", path, f"{d}/p"], check=True)
            return "\n".join(ocr(p) for p in sorted(glob.glob(f"{d}/p*.png")))
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff"):
        return ocr(path)
    return open(path, errors="ignore").read()


def ocr(img):
    return subprocess.run(["tesseract", img, "-", "--psm", "6"], capture_output=True, text=True).stdout


def clip_num(name):
    m = re.search(r"C(\d{3,4})A", name)  # Canon A_0021C677A... -> 677
    if m:
        return m.group(1)
    m = re.findall(r"\d{3,5}", os.path.splitext(os.path.basename(name))[0])
    return m[-1] if m else None


def main():
    a = sys.argv[1:]
    out = "usable.tsv"
    if "-o" in a:
        i = a.index("-o"); out = a[i + 1]; del a[i:i + 2]
    src, docs = a[0], a[1:]
    if os.path.isdir(src):
        items = [(f, f) for f in sorted(os.listdir(src))]
    else:
        items = []
        for ln in open(src):
            p = ln.rstrip("\n").split("\t")
            if len(p) >= 3 and p[0] in ("F", "D"):
                if p[0] == "F":
                    items.append((p[1], p[2]))
            elif len(p) >= 2:
                items.append((p[0], p[1]))
    vids = [(i, n) for i, n in items if os.path.basename(n).lower().endswith(VIDEO_EXT)]
    T = "\n".join(text_of(d) for d in docs)
    U = T.upper()
    words = set(re.findall(r"[A-Z0-9_]+", U))
    excl, keep = [], []
    for i, n in vids:
        stem = os.path.splitext(os.path.basename(n))[0].upper()
        num = clip_num(n)
        hit = stem in U or (num and (num in words or f"C{num}" in words or f"C{num}A" in U))
        (excl if hit else keep).append((i, n, num))
    print(f"{len(vids)} videos, {len(excl)} excluded, {len(keep)} usable")
    print("excluded:", " ".join(sorted(str(x[2] or os.path.basename(x[1])) for x in excl)))
    # names in the document that matched nothing
    names = set(re.findall(r"[A-Z0-9_\-]{8,}\.(?:MP4|MOV|MXF)", U))
    known = {os.path.basename(n).upper() for _, n in vids}
    exnums = {str(x[2]) for x in excl}
    miss = sorted(m for m in names - known if clip_num(m) not in exnums)
    if miss:
        print("WARNING, listed in the document but not found in the raw folder:", *miss, sep="\n  ")
    with open(out, "w") as f:
        for i, n, _ in keep:
            f.write(f"{i}\t{os.path.basename(n)}\n")
    with open(os.path.splitext(out)[0] + "_excluded.txt", "w") as f:
        f.write(" ".join(sorted(str(x[2] or os.path.basename(x[1])) for x in excl)) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()

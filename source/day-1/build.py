#!/usr/bin/env python3
"""Build Day 1 into one self-contained file.   python3 source/day-1/build.py

  source/day-1/day-1.html          the program (edit this)
  source/day-1/sample-data/       made-up sample data (.csv and .xlsx) (make_samples.py makes most of it)

writes
  builds/day-1/Day 1.html                  the program, with the sample data built in (compressed)
  builds/day-1/Day 1 sample data.zip       the same sample files, for people to try importing themselves
"""
import base64
import json
import pathlib
import zipfile
import zlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / "builds" / "day-1"
SAMPLES = sorted(p for p in (HERE / "sample-data").iterdir() if p.suffix in (".csv", ".xlsx"))
PLACEHOLDER = "/*@SAMPLE_FILES@*/[]"


def deflate_raw(data):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(data) + c.flush()


def main():
    src = (HERE / "day-1.html").read_text(encoding="utf-8")
    if src.count(PLACEHOLDER) != 1:
        raise SystemExit("day-1.html must contain %s exactly once" % PLACEHOLDER)
    files = []
    for path in SAMPLES:
        data = path.read_bytes()
        files.append({"name": path.name, "size": len(data), "data": base64.b64encode(deflate_raw(data)).decode("ascii")})
    out = src.replace(PLACEHOLDER, json.dumps(files, separators=(",", ":")))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "Day 1.html").write_text(out, encoding="utf-8")
    # Fixed timestamps so the zip only changes when the samples do.
    with zipfile.ZipFile(OUT / "Day 1 sample data.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for path in SAMPLES:
            info = zipfile.ZipInfo("Day 1 sample data/" + path.name, date_time=(2026, 12, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, path.read_bytes())
    print("Day 1.html: %d KB, %d sample files" % ((OUT / "Day 1.html").stat().st_size // 1024, len(files)))


if __name__ == "__main__":
    main()

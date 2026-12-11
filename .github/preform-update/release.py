"""Used by .github/workflows/preform-update.yml. Reads Formlabs' downloads page and writes to <outdir>:
release.json (newest Windows PreFormServer release, the tracked one, whether it is newer),
release-notes.txt (the page's text for every release newer than the tracked one) and downloads.html.

    python3 .github/preform-update/release.py <tracked version> <outdir>
"""
import html as htmllib
import json
import pathlib
import re
import sys
import urllib.request

PAGE = "https://formlabs.com/support/Formlabs-API-downloads-and-release-notes"
WIN = re.compile(r"https://downloads\.formlabs\.com/PreFormServer/Release/(\d+\.\d+\.\d+)/PreForm_Server_win_[A-Za-z0-9._-]+\.zip")


def key(v):
    return tuple(int(x) for x in v.split("."))


tracked, outdir = sys.argv[1], pathlib.Path(sys.argv[2])
if not re.fullmatch(r"\d+\.\d+\.\d+", tracked):
    sys.exit(f"bad tracked version {tracked!r}")
req = urllib.request.Request(PAGE, headers={"User-Agent": "preform-linux-update-check"})
page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")

versions = sorted({m.group(1) for m in WIN.finditer(page)}, key=key)
if not versions:
    sys.exit(f"no Windows PreFormServer releases found on {PAGE}; the page layout may have changed")
latest = versions[-1]

notes, api = [], {}
for row in re.findall(r"<tr>[\s\S]*?</tr>", page):
    vs = [m.group(1) for m in WIN.finditer(row)]
    if not vs:
        continue
    a = re.search(r"formlabs-local-api-v(\d+\.\d+\.\d+)\.html", row) or re.search(r">\s*(\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?) [Dd]ocumentation\s*<", row)
    for v in vs:
        if a and v not in api:
            api[v] = a.group(1)
    if any(key(v) > key(tracked) for v in vs):
        t = re.sub(r"<li[^>]*>", "\n- ", row)
        t = re.sub(r"<(br|p|tr|td)[^>]*>", "\n", t)
        t = htmllib.unescape(re.sub(r"<[^>]+>", "", t))
        notes.append(re.sub(r"\n\s*\n+", "\n", t).strip())

outdir.mkdir(parents=True, exist_ok=True)
(outdir / "downloads.html").write_text(page)
(outdir / "release-notes.txt").write_text("\n\n----\n\n".join(notes) + "\n")
summary = {
    "tracked": tracked,
    "trackedApiVersion": api.get(tracked),
    "latest": {"version": latest, "apiVersion": api.get(latest)},
    "newer": key(latest) > key(tracked),
}
(outdir / "release.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary))

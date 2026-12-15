import re, html, sys, urllib.request
def ls(fid):
    s = urllib.request.urlopen(f"https://drive.google.com/embeddedfolderview?id={fid}").read().decode("utf-8", "ignore")
    out = []
    for m in re.finditer(r'<a href="([^"]+)"[^>]*>.*?flip-entry-title">([^<]+)<', s, re.S):
        url, name = m.group(1), html.unescape(m.group(2))
        k = re.search(r'/folders/([A-Za-z0-9_-]+)', url); f = re.search(r'/file/d/([A-Za-z0-9_-]+)', url)
        out.append(("D", k.group(1), name) if k else ("F", f.group(1) if f else url, name))
    return out
def walk(fid, path="", depth=0):
    for t, i, n in ls(fid):
        print(f"{t}\t{i}\t{path}/{n}", flush=True)
        if t == "D" and depth < 3:
            walk(i, f"{path}/{n}", depth + 1)
walk(sys.argv[1])

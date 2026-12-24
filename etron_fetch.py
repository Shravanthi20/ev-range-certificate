"""Fetches the parts of the Audi e-tron files that etron_trips.py needs (doi:10.25740/yx490wc6642, CC BY-NC-ND 4.0): about 1.3 of 18 GB.
Uses HTTP range requests with six connections; files that exist are skipped, so it can be repeated. python -I etron_fetch.py <data dir>"""
import sys, json, os, struct, time, threading, http.client, urllib.parse
from concurrent.futures import ThreadPoolExecutor
HOST, ID = "stacks.stanford.edu", "yx490wc6642"; loc = threading.local()


def listing(o):
    if isinstance(o, dict):
        if "filename" in o and "size" in o: yield o["filename"], o["size"]
        for v in o.values(): yield from listing(v)
    elif isinstance(o, list):
        for v in o: yield from listing(v)


def files():
    for k in range(4):
        try: c = http.client.HTTPSConnection("purl.stanford.edu", timeout=60); c.request("GET", f"/{ID}.json"); return sorted(f for f in listing(json.loads(c.getresponse().read())["structural"]) if f[0].startswith("Field"))
        except (OSError, http.client.HTTPException) as e: err = e; time.sleep(3 + 5 * k)
    raise err


def part(name, a, b):
    for k in range(5):
        try:
            if not getattr(loc, "c", None): loc.c = http.client.HTTPSConnection(HOST, timeout=40)
            loc.c.request("GET", f"/file/druid:{ID}/" + urllib.parse.quote(name), headers={"Range": f"bytes={a}-{b}"}); r = loc.c.getresponse(); d = r.read()
            if r.status == 206: return d
            raise OSError(f"status {r.status}")
        except (OSError, http.client.HTTPException) as e: loc.c = None; err = e; time.sleep(1 + 2 * k)
    raise err


def one(f, out):
    """header, odometer and SOC; for a drive also the temperatures (the variables are stored in alphabetical order)"""
    name, size = f; kind = name.split("/")[1]; p = f"{out}/parts/{kind}/{os.path.basename(name)}.part"
    if os.path.exists(p): return
    h = part(name, 0, 511); i = 128
    while i + 8 <= len(h): n = struct.unpack("<II", h[i:i + 8])[1]; a = i + 8 + n; i = a
    if kind == "Charging": body = part(name, a, min(size - 1, a + 4095))
    else:
        body = part(name, a, min(size - 1, a + int(1.05 * n) + 20000)); j = 0
        for _ in range(4):
            if a + j >= size: break
            while len(body) < j + 8 and a + len(body) < size: body += part(name, a + len(body), min(size - 1, a + len(body) + 65535))
            e = j + 8 + struct.unpack("<II", body[j:j + 8])[1]
            if len(body) < e: body += part(name, a + len(body), min(size - 1, a + e + 7))
            j = e
        body = body[:j]
    open(p + ".tmp", "wb").write(h[:128] + body); os.replace(p + ".tmp", p)


if __name__ == "__main__":
    out = sys.argv[1]; F = files(); [os.makedirs(f"{out}/{d}", exist_ok=True) for d in ("parts/Driving", "parts/Charging", "charge_full")]
    with ThreadPoolExecutor(6) as X: list(X.map(lambda f: one(f, out), F))
    for name, _ in [f for f in F if "/Charging/" in f[0]][:24]:                # complete files of the first charges, for the capacity
        p = f"{out}/charge_full/{os.path.basename(name)}"
        if not os.path.exists(p): open(p, "wb").write(part(name, 0, dict(F)[name] - 1))
    print(len(F), "files listed;", {d: len(os.listdir(f"{out}/{d}")) for d in ("parts/Driving", "parts/Charging", "charge_full")})

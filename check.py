#!/usr/bin/env python3
"""Keep only Free-TV/IPTV channels whose HLS manifest actually responds."""
import concurrent.futures
import re
import sys
import time
import urllib.parse
import urllib.request

UPSTREAM = "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlist.m3u8"
UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url, timeout=8, limit=131072):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(limit).decode("utf-8", "replace"), r.geturl()


def parse(text):
    entries, extinf = [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            extinf = line
        elif line.startswith("http"):
            if extinf:
                entries.append((extinf, line))
            extinf = None
    return entries


def best_variant(body):
    """Highest-bandwidth variant of a master playlist: (url, bandwidth, height)."""
    best, lines = None, body.splitlines()
    for i, l in enumerate(lines):
        if l.startswith("#EXT-X-STREAM-INF:"):
            m = re.search(r"BANDWIDTH=(\d+)", l)
            bw = int(m.group(1)) if m else 0
            m = re.search(r"RESOLUTION=\d+x(\d+)", l)
            h = int(m.group(1)) if m else 0
            url = next((x.strip() for x in lines[i + 1:]
                        if x.strip() and not x.startswith("#")), None)
            if url and (best is None or bw > best[1]):
                best = (url, bw, h)
    return best


def probe(url):
    """(height, bandwidth, -latency) if manifest, variant and first segment
    all respond; None otherwise. Latency rounded to 0.5s to keep daily order stable."""
    t0 = time.monotonic()
    try:
        body, base = fetch(url)
        if "#EXTM3U" not in body:
            return None
        h = bw = 0
        v = best_variant(body)
        if v:
            vurl, bw, h = v
            body, base = fetch(urllib.parse.urljoin(base, vurl))
            if "#EXTM3U" not in body:
                return None
        seg = next((l.strip() for l in body.splitlines()
                    if l.strip() and not l.startswith("#")), None)
        if not seg:
            return None
        fetch(urllib.parse.urljoin(base, seg), limit=65536)
        return (h, bw, -round((time.monotonic() - t0) * 2) / 2)
    except Exception:
        return None


def main():
    text, _ = fetch(UPSTREAM, 30, limit=10_000_000)
    entries = parse(text)
    assert len(entries) >= text.count("#EXTINF") * 0.9, "parsed far fewer entries than EXTINF lines"
    with concurrent.futures.ThreadPoolExecutor(64) as ex:
        scores = list(ex.map(lambda e: probe(e[1]), entries))
    kept = [(e, s) for e, s in zip(entries, scores) if s]
    kept.sort(key=lambda x: x[1], reverse=True)
    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n" + "".join(f"{i}\n{u}\n" for (i, u), _ in kept))
    print(f"{len(kept)}/{len(entries)} channels alive")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        es = parse('#EXTM3U\n#EXTINF:-1 tvg-id="x",X\nhttp://a/1.m3u8\n'
                   '#EXTINF:-1,Y\nrtsp://b/2\n#EXTINF:-1,Z\nhttps://c/3.m3u8\n')
        assert es == [('#EXTINF:-1 tvg-id="x",X', 'http://a/1.m3u8'),
                      ('#EXTINF:-1,Z', 'https://c/3.m3u8')], es
        master = ('#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=800000,RESOLUTION=640x360\nlow.m3u8\n'
                  '#EXT-X-STREAM-INF:BANDWIDTH=5000000,RESOLUTION=1920x1080\nhi.m3u8\n')
        assert best_variant(master) == ('hi.m3u8', 5000000, 1080), best_variant(master)
        assert best_variant('#EXTM3U\n#EXTINF:6,\nseg0.ts\n') is None
        print("selftest ok")
    else:
        main()

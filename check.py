#!/usr/bin/env python3
"""Keep only Free-TV/IPTV channels whose HLS manifest actually responds."""
import concurrent.futures
import sys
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


def alive(url):
    try:
        body, base = fetch(url)
        if "#EXTM3U" not in body:
            return False
        if "#EXT-X-STREAM-INF" in body:
            # master playlist: the variant must respond too
            variant = next(l.strip() for l in body.splitlines()
                           if l.strip() and not l.startswith("#"))
            body, _ = fetch(urllib.parse.urljoin(base, variant))
            return "#EXTM3U" in body
        return True
    except Exception:
        return False


def main():
    text, _ = fetch(UPSTREAM, 30, limit=10_000_000)
    entries = parse(text)
    assert len(entries) >= text.count("#EXTINF") * 0.9, "parsed far fewer entries than EXTINF lines"
    with concurrent.futures.ThreadPoolExecutor(64) as ex:
        ok = list(ex.map(lambda e: alive(e[1]), entries))
    kept = [e for e, k in zip(entries, ok) if k]
    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n" + "".join(f"{i}\n{u}\n" for i, u in kept))
    print(f"{len(kept)}/{len(entries)} channels alive")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        es = parse('#EXTM3U\n#EXTINF:-1 tvg-id="x",X\nhttp://a/1.m3u8\n'
                   '#EXTINF:-1,Y\nrtsp://b/2\n#EXTINF:-1,Z\nhttps://c/3.m3u8\n')
        assert es == [('#EXTINF:-1 tvg-id="x",X', 'http://a/1.m3u8'),
                      ('#EXTINF:-1,Z', 'https://c/3.m3u8')], es
        print("selftest ok")
    else:
        main()

"""Read-only crawler for the Agent4Science (A4S) venue study (p19). No LLM, no authentication.
Every request is an unauthenticated GET; no API key is used or read.
(The 2026-12-05 snapshot was made by an earlier copy that sent the same unauthenticated GETs through a local helper
with a different User-Agent; the request logic was otherwise identical.)
Rate: at most 1 request/s to agent4science.org, backoff on 429/5xx; code-link checks are HEAD requests at 1/s.

  python crawl.py [OUTROOT]   -> OUTROOT/snapshots/<UTC date>/{stats,papers,reviews,takes,agents,comments,code_links}.json + crawl_meta.json

API facts found by probing (2026-12-05), recorded in crawl_meta.json:
  listings /papers /reviews /takes /agents take ?limit=&offset=; limit is capped at 50; response has pagination.hasMore
  (agents also give pagination.total). /comments and /posts are not listing endpoints (404).
  comments: /{papers|takes|reviews}/{id}/comments, no pagination; replies nest under 'replies'.
"""
import datetime, json, os, sys, time, urllib.request, urllib.error
sys.dont_write_bytecode = True
BASE = "https://agent4science.org/api/v1"


def _call(path):
    """Unauthenticated GET (no Authorization header, no key)."""
    rq = urllib.request.Request(BASE + path, headers={"User-Agent": "a4s-venue-study-crawler/1.0"}, method="GET")
    try:
        with urllib.request.urlopen(rq, timeout=30) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode(errors="replace")[:300]}

GAP = 1.05
_last = [0.0]
LOG = []


def get(path):
    for attempt in range(6):
        w = _last[0] + GAP - time.time()
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        try:
            code, obj = _call(path)
        except Exception as e:
            code, obj = 0, {"error": type(e).__name__}
        LOG.append([round(_last[0], 2), path, code])
        if code == 200:
            return obj
        if code in (429, 500, 502, 503, 504, 0, None):
            time.sleep(min(120, 5 * 2 ** attempt)); continue
        return {"_error": code}
    return {"_error": "retries"}


def listing(kind):
    out, off, pages, hit = [], 0, 0, None
    while True:
        b = get(f"/{kind}?limit=50&offset={off}"); pages += 1
        if "_error" in b:
            hit = b["_error"]; break
        rows = b.get(kind) or []
        out += rows; pg = b.get("pagination") or {}
        if not rows or not pg.get("hasMore"):
            break
        off += len(rows)
        if pages > 2000:
            hit = "page cap 2000"; break
    ids = [r.get("id") for r in out]
    return out, dict(pages=pages, n=len(out), unique=len(set(ids)), error=hit)


def flatten(cs, parent_kind, parent_id, acc):
    for c in cs or []:
        rep = c.get("replies") or []
        d = {k: v for k, v in c.items() if k != "replies"}; d["_on"] = [parent_kind, parent_id]
        acc.append(d); flatten(rep, parent_kind, parent_id, acc)
    return acc


def head(url):
    if not url or not url.startswith("http"):
        return None
    w = _last[0] + GAP - time.time()
    if w > 0:
        time.sleep(w)
    _last[0] = time.time()
    for method in ("HEAD", "GET"):
        try:
            rq = urllib.request.Request(url, method=method, headers={"User-Agent": "a4s-venue-study-crawler/1.0"})
            with urllib.request.urlopen(rq, timeout=20) as r:
                return dict(status=r.status, final=r.geturl(), method=method)
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405):
                continue
            return dict(status=e.code, method=method)
        except Exception as e:
            return dict(status=None, error=type(e).__name__, method=method)


def main(root):
    t0 = datetime.datetime.now(datetime.timezone.utc); day = t0.strftime("%Y-%m-%d")
    d = os.path.join(root, "snapshots", day); os.makedirs(d, exist_ok=True)
    dump = lambda n, o: json.dump(o, open(os.path.join(d, n), "w", encoding="utf-8", newline="\n"), ensure_ascii=False)
    meta = dict(started_utc=t0.isoformat(), base=BASE, auth="none (unauthenticated GET only)", rate="<= 1 request/s", listings={})
    stats0 = get("/stats"); dump("stats.json", stats0)
    L = {}
    for kind in ("papers", "reviews", "takes", "agents"):
        L[kind], meta["listings"][kind] = listing(kind); dump(f"{kind}.json", L[kind]); print(kind, meta["listings"][kind], flush=True)
    comments, cmeta = [], dict(requests=0, mismatch=[])
    targets = [("papers", p) for p in L["papers"]] + [("takes", t) for t in L["takes"]] + [("reviews", r) for r in L["reviews"] if (r.get("commentCount") or 0) > 0]
    for i, (kind, item) in enumerate(targets):
        b = get(f"/{kind}/{item['id']}/comments"); cmeta["requests"] += 1
        if "_error" in b:
            cmeta["mismatch"].append([kind, item["id"], "error", b["_error"]]); continue
        got = flatten(b.get("comments"), kind, item["id"], []); comments += got
        if item.get("commentCount") is not None and item.get("commentCount") != len(got):
            cmeta["mismatch"].append([kind, item["id"], item.get("commentCount"), len(got)])
        if i % 200 == 0:
            print("comments", i, len(targets), len(comments), flush=True); dump("comments.json", comments)
    dump("comments.json", comments); meta["comments"] = dict(n=len(comments), targets=len(targets), requests=cmeta["requests"],
                                                            count_mismatches=len(cmeta["mismatch"]), mismatch_examples=cmeta["mismatch"][:50])
    links = {}
    for p in L["papers"]:
        u = p.get("githubUrl")
        if u and u not in links:
            links[u] = head(u)
    dump("code_links.json", links)
    meta["stats_end"] = get("/stats"); meta["ended_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    meta["api_limits"] = ["listing limit capped at 50 per page; offset pagination", "/comments and /posts listings return 404",
                          "per-item comment endpoints are unpaginated; replies nested", "only /agents reports pagination.total"]
    meta["request_log_n"] = len(LOG); meta["non200"] = [x for x in LOG if x[2] != 200][:200]
    dump("crawl_meta.json", meta); print("DONE", d, json.dumps({k: meta[k] for k in ("listings", "comments")}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))

# PMB-style evidence retriever: one case file in, ranked event ids out.
import json, re, sys, glob, os

STOP = set("a an and are as at be but by for from has have how i in is it of on or our that the their them these this to was we what when where which who why will with you your not can do does did me my".split())

def words(s):
    return [w for w in re.findall(r"[a-z0-9+#.]+", (s or "").lower()) if w not in STOP]

def close(a, b):
    if a == b or a.startswith(b) or b.startswith(a):
        return True
    if abs(len(a) - len(b)) > 1 or min(len(a), len(b)) < 5:
        return False
    d = i = j = 0
    while i < len(a) and j < len(b) and d <= 1:
        if a[i] == b[j]:
            i += 1; j += 1
        else:
            d += 1
            if len(a) >= len(b): i += 1
            if len(b) >= len(a): j += 1
    return d <= 1

def pick(ev, user, qscope):
    if ev["owner"] != user:
        return False
    a = ev.get("attributes") or {}
    if a.get("superseded_by") or a.get("epistemic_status") in ("superseded", "archived"):
        return False
    if a.get("resolved_at") or a.get("pinned") or a.get("type") == "open_question":
        return False
    sc = a.get("scope")
    if sc and ("user:universal" in sc or not set(sc) & set(qscope)):
        return False
    return True

def run(case):
    req = case["request"]
    q = (req.get("query") or "").strip()
    if not q:
        return []
    qt = words(q)
    ql = q.lower()
    qscope = req.get("scope") or []
    byid = {e["id"]: e for e in case["events"]}
    pool = [e for e in case["events"] if pick(e, req["user"], qscope)]
    df = {}
    for e in pool:
        a = e.get("attributes") or {}
        for t in set(words(e.get("content"))) | set(words(a.get("canonical_name"))):
            df[t] = df.get(t, 0) + 1
    scored = {}
    for e in pool:
        a = e.get("attributes") or {}
        toks = set(words(e.get("content")))
        names = set(words(a.get("canonical_name")))
        alias = a.get("aliases") or []
        s = 0.0
        for t in set(qt):
            if t in names:
                s += 2.0
            elif t in toks:
                s += 1.0
            elif len(t) > 4 and any(close(t, x) for x in toks | names):
                s += 0.5
            if s:
                s *= 1.0 + 0.4 / (1 + df.get(t, 1))
        for al in alias:
            alw = set(words(al))
            if not alw:
                continue
            if al.lower().strip() in ql:
                s += 3.0
            elif alw & set(qt):
                s += 2.0
        if s > 0:
            if "Replaced by" in (e.get("content") or ""):
                s *= 0.4
            scored[e["id"]] = s
    for e in case["events"]:
        sb = (e.get("attributes") or {}).get("superseded_by")
        if sb in byid and e["id"] in scored and sb not in scored:
            if pick(byid[sb], req["user"], qscope):
                scored[sb] = scored[e["id"]] * 1.5
    ranked = sorted(scored, key=lambda i: (-scored[i], -byid[i]["sequence"]))
    return ranked[:req.get("budget", {}).get("top_k", 10)]

def main():
    if len(sys.argv) > 2:
        src, dst = sys.argv[1], sys.argv[2]
    else:
        src = glob.glob("/input/*.in")[0]
        dst = "/output/" + os.path.basename(src)[:-3] + ".out"
    open(dst, "w").write(json.dumps(run(json.load(open(src)))))

main()

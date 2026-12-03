# PMB gold-rule retrieval: /input/<id>.in -> /output/<id>.out (ranked evidence ids)
import json, re, sys, os, glob, math

SW = frozenset("a also an and any are as at be been but by can did do does each for from get give go has have how i in into is it its like me my need no nor not of on one open or our should so some tell such than that the their them these this to two us up want was we were what when where which who why will with you your".split())
SUF = ("ments", "ment", "tion", "ings", "ing", "ers", "er", "es", "ed", "ly", "e", "s")

def k(s):
    return re.findall(r"[a-z0-9]+", (s or "").lower())

def core(w):
    for su in SUF:
        if len(w) - len(su) >= 4 and w.endswith(su):
            return w[: -len(su)]
    return w

def lev(a, b):
    if abs(len(a) - len(b)) > 2:
        return 9
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]

def typo(a, b):
    if min(len(a), len(b)) < 5 or lev(a, b) > (2 if max(len(a), len(b)) >= 9 else 1):
        return False
    ga = {a[i:i + 2] for i in range(len(a) - 1)}
    gb = {b[i:i + 2] for i in range(len(b) - 1)}
    return len(ga & gb) >= 0.6 * max(len(ga), len(gb))

SYN = {"live": ["moved", "based", "resid", "settl"], "lives": ["moved"], "living": ["moved"],
       "reside": ["moved", "based"], "relocat": ["moved"], "home": ["moved", "based"]}

def morph(w, c):
    return (c.startswith(w) or w.startswith(c)) and (max(w, c, key=len)[min(len(w), len(c)):] in SUF) or typo(w, c)

def ok(ev, user, qsc):
    if ev["owner"] != user:
        return False
    a = ev.get("attributes") or {}
    if a.get("pinned") or a.get("resolved_at") or a.get("type") == "open_question":
        return False
    if a.get("superseded_by") or a.get("epistemic_status") in ("superseded", "archived"):
        return False
    es = set(a.get("scope") or [])
    return not ("user:universal" in es or (es and qsc and not es & qsc))

def solve(D):
    d = D["request"]
    q = k(d.get("query"))
    Q = {core(w): w for w in q if w not in SW}
    if not Q:
        return []
    C = set(d.get("scope") or [])
    pool = []
    for e in D["events"]:
        if ok(e, d["user"], C):
            a = e.get("attributes") or {}
            av = set().union(*[set(k(x)) for x in a.get("aliases") or []]) if a.get("aliases") else set()
            cn = set(k((a.get("canonical_name") or "").replace("_", " ")))
            pool.append([e, {core(x) for x in av}, {core(x) for x in cn}, {core(x) for x in k(e.get("content"))}, a])
    if not pool:
        return []
    df = {}
    for _, av, cn, ct, _ in pool:
        for t in av | cn | ct:
            df[t] = df.get(t, 0) + 1
    N = len(pool) + 1
    hits = []
    for e, av, cn, ct, a in pool:
        v = 0.0
        strong = weak = 0
        for t, w in Q.items():
            x = 0.0
            if t in av | cn:
                x, strong = 2.0, strong + 1
            elif t in ct:
                x, weak = 1.2, weak + 1
            elif len(t) > 3:
                if any(morph(t, c) for c in av | cn):
                    x, strong = 1.3, strong + 1
                elif any(morph(t, c) for c in ct):
                    x, weak = 0.7, weak + 1
                elif t in SYN and any(c.startswith(p) for c in ct for p in SYN[t]):
                    x, strong = 1.2, strong + 1
            if x:
                v += x * math.log(1 + N / (df.get(t, 0) + 0.5))
        phrase = " " + " ".join(q) + " "
        for al in a.get("aliases") or []:
            if " " + " ".join(k(al)) + " " in phrase:
                v += 1.5
                strong += 1
        if v >= 1.6 and (strong or weak >= 2):
            hits.append((-v, -e["sequence"], e["id"]))
    return [i for _, _, i in sorted(hits)[: d.get("budget", {}).get("top_k", 10)]]

def main():
    if len(sys.argv) > 2:
        src, dst = sys.argv[1], sys.argv[2]
    else:
        src = glob.glob("/input/*.in")[0]
        dst = "/output/" + os.path.basename(src)[:-3] + ".out"
    open(dst, "w").write(json.dumps(solve(json.load(open(src)))))

main()

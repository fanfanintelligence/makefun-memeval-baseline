import json,os,re,math
S = set("a all an and any are as at bad be been both but by close did do does each errors first for from get give good had has have here how if in is it its know last make many more most much new next no nor not of old on open or own part right same so some sort state such sure take than that the then there these thing think this those up us use want was way we were what when where which who whom why with wrong connection stack i s m t d re ve ll y u o".split())
U = "s es ed d ing ly".split()
I = os.environ.get("MF_IN","/input")
f = os.listdir(I)[0]
D = json.load(open(I+"/"+f))
d = D["request"]
k = lambda x: re.findall("[a-z0-9]+",x.lower())
g = lambda x: {x[i:i+2] for i in range(len(x)-1)}
q = sorted(set(k(d.get("query") or " ")) - S)
r = []

if q:
  Q = set(q); C = set(d["scope"]); E = []; B = set()
  for e in D["events"]:
    a = e.get("attributes") or {}
    A = [set(k(x)) for x in a.get("aliases") or []]
    sa = set(k((a.get("canonical_name") or "").replace("_"," ")))
    sa |= {t for s in A if s <= Q for t in s}
    es = set(a.get("scope") or [])
    if ((e["owner"] == d["user"]) &
        (a.get("epistemic_status") in [None,"active","inferred"]) ==
        (a.get("type") != "open_question") > 0 and
        not any(map(a.get,["pinned","superseded_by","resolved_at"])) and
        ("user:universal" not in es) and
        (not es or not C or es & C)):
      E.append([set(k(e["content"])),sa,set().union(*A,sa),e["sequence"],e["id"]])
    else:
      B |= set().union(*A,sa)
  if E:
    t1 = any(
      t not in set().union(*[x[0] | x[2] for x in E])
      and t in B and len(t) > 3
      for t in q
    )
    D = {}
    for e in E:
      for t in e[0] | e[2]:
        D[t] = D.get(t,0) + 1
    N = len(E) + 1; T = []
    for e in E:
      v = w = 0
      for t in q:
        x = 1.5 if t in e[1] else 1 if t in e[0] else 0
        p = x > 1
        if not x and t not in S:
          p = 0
          for sr,z in ((e[2],1.275),(e[0],.85)):
            for b in sr:
              if len(t) > 4 < len(b) and ((t.startswith(b) and t[len(b):] not in U) or b.startswith(t)):
                x = z
                break
            if x:
              break
          for sr,z in ((e[2],.9),(e[0],.6)) if not x else ():
            for b in sr:
              if len(t) > 3 < len(b) and len(g(t) & g(b)) >= .62 * max(len(g(t)),len(g(b))):
                x = z
                break
            if x:
              break
        if x:
          v += x * math.log(1 + N / (D.get(t,0) + .5)); w |= p
      if v >= 1.3 and (not t1 or w or v > 3.69):
        T.append((-v, e[3], e[4]))
    r = [i for _,_,i in sorted(T)[:10]]
open(os.environ.get("MF_OUT","/output")+"/"+f[:-3]+".out","w").write(json.dumps(r))

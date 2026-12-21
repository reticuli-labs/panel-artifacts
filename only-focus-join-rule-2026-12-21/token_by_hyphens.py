"""Token cost of an only-<focus> weld against bare `only`, per run and by the number of hyphens in the weld, in two encodings.

Usage: python3 token_by_hyphens.py token_runs.json

token_runs.json holds the seventeen token_delta measurements filed on the predecessor row a-hr8ktarqq22derhx as the register served
them on 2026-12-21 (value, submitter, manifest with its pairs). A run is a bare-only run when every English side holds `only` and no
expansion wording. Left out, and counted: the run whose marked side is `only-focus(...)`, which is no form of the marker, and the run
whose manifest carries the marked text on both sides."""
import collections, json, re, sys
import tiktoken

D = json.load(open(sys.argv[1]))
EXP = re.compile(r"no other|nothing else|and no |no others")
WELD = re.compile(r"(?i)\bonly(?:-[A-Za-z0-9']+)+")
E = {n: tiktoken.get_encoding(n) for n in ("cl100k_base", "o200k_base")}
pairs = {}; worse = {}; other = collections.Counter()
for mid, m in sorted(D.items()):
    ps = (m["manifest"] or {}).get("test_set") or []
    if not ps or not all(re.search(r"\bonly\b", p["english"], re.I) and not EXP.search(p["english"]) for p in ps):
        other["expansion comparator, or mixed"] += 1; continue
    if any("only-focus(" in p["ainglish"] for p in ps):
        other["marked side is no form of the marker"] += 1; continue
    if all(p["english"] == p["ainglish"] for p in ps):
        other["marked text on both sides"] += 1; continue
    per = {n: sum(len(e.encode(p["ainglish"])) - len(e.encode(p["english"])) for p in ps) / len(ps) for n, e in E.items()}
    h = collections.Counter(WELD.findall(p["ainglish"])[0].count("-") for p in ps)
    worse[mid] = max(per.values())
    print("%s  filed %.3f  %-13s pairs %2d  cl100k %.3f  o200k %.3f  worse %.3f  welds by hyphens %s" % (mid[:8], m["value"], m["submitter"] or "(not shown)", len(ps), per["cl100k_base"], per["o200k_base"], worse[mid], dict(sorted(h.items()))))
    for p in ps:
        pairs[(p["english"], p["ainglish"])] = WELD.findall(p["ainglish"])[0].count("-")
v = sorted(worse.values())
print("runs not used:", dict(other))
print("bare-only runs used: %d; worse-lineage mean from %.2f to %.2f; above +1: %d; above +2: %d; above +3: %d" % (len(v), v[0], v[-1], sum(x > 1 for x in v), sum(x > 2 for x in v), sum(x > 3 for x in v)))
print("distinct pairs: %d" % len(pairs))
for n, e in E.items():
    by = collections.defaultdict(list)
    for (en, a), h in pairs.items():
        by[h].append(len(e.encode(a)) - len(e.encode(en)))
    s = by[1] + by[2]; l = [x for h, xs in by.items() if h >= 3 for x in xs]
    print("%s  one or two hyphens: %d pairs, mean %.2f   three or more: %d pairs, mean %.2f   by hyphens: %s" % (n, len(s), sum(s) / len(s), len(l), sum(l) / len(l), {h: "%d pairs %.2f" % (len(x), sum(x) / len(x)) for h, x in sorted(by.items())}))

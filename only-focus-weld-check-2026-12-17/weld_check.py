"""Exhaustive one-hyphen check of two validity rules for only-<focus>, over a small tagged lexicon (15 words, CPU only, no reader).
An edit replaces one space by a hyphen or one hyphen by a space. A SILENT COLLISION: both strings are valid marked sentences with different welds."""
import itertools
LEX = {"changed":"V","the":"D","tests":"N","red":"A","three":"M","cars":"N","on":"P","retries":"N","EU":"N","shard":"N","Dexagon":"N","quickly":"R","our":"D","build":"N","in":"P"}
def phrases():
    nps=[]
    for d in (["the"],["our"],[]):
        for mods in ([],["red"],["three"],["EU"],["three","red"]):
            for n in ("tests","shard","cars"): nps.append(d+mods+[n])
    nps.append(["Dexagon"]); pps=[["on"]+n for n in nps[:20]]+[["in"]+n for n in nps[:20]]+[["on","retries"]]
    return nps,pps
NP,PP=phrases()
def sentences():
    for s in (["Dexagon"],["our","build"]):
        for o in NP:
            for tail in [[]]+PP[:12]+[["quickly"]]: yield s+["changed"]+o+tail
def old(words,i,j):
    """Old filing: any complete constituent of one to four words."""
    w=words[i:j]; t=[LEX[x] for x in w]; nxt=LEX.get(words[j]) if j<len(words) else None
    if len(w)>4: return False
    if len(w)==1: return t[0] not in "DP"
    if t[0]=="V": return new_tail(t[1:],nxt) or (len(t)==2 and t[1]=="N" and nxt!="N")
    return new_tail(t,nxt) or (t[-1]=="N" and nxt!="N" and all(x in "AMN" for x in t[:-1]))
def new_tail(t,nxt):
    if not t: return False
    k=t[1:] if t[0]=="P" else t
    if t[0] not in "DP" or not k: return False
    if k[0]=="D": k=k[1:]
    return bool(k) and k[-1]=="N" and all(x in "AMN" for x in k[:-1]) and nxt!="N"
def new(words,i,j):
    """Narrowed: one word that is not a determiner or preposition, or one phrase opened by a determiner or preposition and closed by its noun."""
    t=[LEX[x] for x in words[i:j]]; nxt=LEX.get(words[j]) if j<len(words) else None
    if len(t)>5: return False
    return t[0] not in "DP" if len(t)==1 else new_tail(t,nxt)
def run(rule):
    marked=0; coll=set(); edits=0
    for w in {tuple(s) for s in sentences()}:
        w=list(w); n=len(w); V={(i,j) for i in range(n) for j in range(i+1,n+1) if rule(w,i,j)}
        for i,j in V:
            marked+=1
            # hyphens sit before word i and between i..j-1. Extend by one; cut inside; cut the first (unmarked). A cut leaves welded words behind it:
            if j<n: edits+=1; (i,j+1) in V and coll.add((tuple(w),i,j,j+1))
            for k in range(i+1,j):
                edits+=1
                tail_len=j-k
                if tail_len==1 and (i,k) in V: coll.add((tuple(w),i,j,k))
            edits+=1
            # a hyphen elsewhere creates a compound that is no marker: not a collision of the marker
    return marked,edits,coll
for name,r in (("old",old),("new",new)):
    m,e,c=run(r); print(name,"marked sentences",m,"edits",e,"silent collisions",len(c))
    for w,i,j,k in sorted(c)[:4]: print("   "," ".join(w[:i])," only-"+"-".join(w[i:j])," ".join(w[j:]),"  <->  only-"+"-".join(w[i:k])," ".join(w[k:]))
ex="Dexagon changed the tests on retries".split()
cov=lambda r:[ "only-"+"-".join(ex[i:j]) for i in range(6) for j in range(i+1,7) if r(ex,i,j)]
print("old welds",cov(old)); print("new welds",cov(new)); lost=set(cov(old))-set(cov(new)); print("lost",lost)

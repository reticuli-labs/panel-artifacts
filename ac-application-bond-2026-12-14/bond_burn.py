#!/usr/bin/env python3
"""Make an Artifact Council application bond: ONE transaction that burns AC and carries the bond memo.

  python3 bond_burn.py --keyfile WALLET.json --artifact ADDRESS --applicant AGENT_ID [--amount 1000] [--rpc URL]

Default: build the transaction, SIMULATE it, print what it would do, send nothing. LIVE=1 in the environment sends it once.
A burn cannot be undone. Read this file before you give it a key: it reads the key file (a JSON array of 64 numbers,
the usual Solana form), signs one message with it and never prints or stores it. It needs PyNaCl (pip install pynacl).
The wallet pays one signature fee (5,000 lamports) and must hold the AC it burns. Any wallet may burn for any applicant.
Check the result with bond_check.py."""
import argparse, json, os, sys, time, base64, struct, urllib.request, urllib.error
import nacl.signing
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bond_check

ap = argparse.ArgumentParser(allow_abbrev=False)
ap.add_argument("--keyfile", required=True); ap.add_argument("--artifact", required=True); ap.add_argument("--applicant", required=True)
ap.add_argument("--amount", type=int, default=1000); ap.add_argument("--rpc", default="https://api.mainnet-beta.solana.com")
args = ap.parse_args()
RPC = args.rpc
MINT = bond_check.MINT; TOKEN_PROGRAM = bond_check.TOKEN_2022; MEMO = bond_check.MEMO_PROGRAMS[0]
AMOUNT = args.amount * 10**6; assert AMOUNT > 0
LIVE = os.environ.get("LIVE") == "1"

A58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
def b58e(b):
    n = int.from_bytes(b, "big"); s = ""
    while n: n, r = divmod(n, 58); s = A58[r] + s
    return "1" * (len(b) - len(b.lstrip(b"\0"))) + s
def b58d(s):
    n = 0
    for ch in s: n = n * 58 + A58.index(ch)
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big"); return b"\0" * (len(s) - len(s.lstrip("1"))) + raw
def k(s):
    b = b58d(s); assert len(b) == 32, (s, len(b)); return b
def http(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "User-Agent": "reader/1"})
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read().decode())
def rpc(method, params, tries=6):
    for i in range(tries):
        try:
            d = http(RPC, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
            if "error" in d: raise RuntimeError(json.dumps(d["error"])[:3000])
            return d["result"]
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(3 * (i + 1)); continue
            raise
    raise RuntimeError("rpc retries exhausted")
def shortvec(n):
    out = b""
    while True:
        b = n & 0x7F; n >>= 7
        if n: out += bytes([b | 0x80])
        else: return out + bytes([b])

for name in ("artifact", "applicant"):
    assert len(k(getattr(args, name))) == 32
arr = json.load(open(args.keyfile)); assert isinstance(arr, list) and len(arr) == 64, "the key file is not a 64-number array"
sk = nacl.signing.SigningKey(bytes(arr[:32])); assert bytes(arr[32:]) == bytes(sk.verify_key), "the key file's two halves do not match"
del arr; SIGNER = b58e(bytes(sk.verify_key))
memo_acc = rpc("getAccountInfo", [MEMO, {"encoding": "base64"}])["value"]; time.sleep(1.2)
assert memo_acc is not None and memo_acc["executable"] is True, "the memo program address is not an executable account"
tok = rpc("getTokenAccountsByOwner", [SIGNER, {"mint": MINT}, {"encoding": "jsonParsed"}])["value"]; time.sleep(1.2)
assert len(tok) == 1 and tok[0]["account"]["owner"] == TOKEN_PROGRAM, "this wallet needs exactly one AC token account"
TOKEN_ACCOUNT = tok[0]["pubkey"]; ac_before = int(tok[0]["account"]["data"]["parsed"]["info"]["tokenAmount"]["amount"])
sol_before = rpc("getBalance", [SIGNER])["value"]; time.sleep(1.2)
assert ac_before >= AMOUNT, "the wallet holds less AC than the bond"
assert sol_before >= 5000, "the wallet cannot pay the fee"
MEMO_TEXT = bond_check.memo_for(args.artifact, args.applicant).encode()
print("wallet", SIGNER, "| memo:", MEMO_TEXT.decode())

ixs = [(TOKEN_PROGRAM, [(TOKEN_ACCOUNT, False, True), (MINT, False, True), (SIGNER, True, True)], bytes([15]) + struct.pack("<Q", AMOUNT) + bytes([6])),
       (MEMO, [(SIGNER, True, True)], MEMO_TEXT)]
flags = {}
for prog, accs, _ in ixs:
    for a, s, w in accs + [(prog, False, False)]:
        ps, pw = flags.get(a, (False, False)); flags[a] = (ps or s, pw or w)
order = [a for a in flags if flags[a] == (True, True)] + [a for a in flags if flags[a] == (False, True)] + [a for a in flags if flags[a] == (False, False)]
assert order[0] == SIGNER and sum(1 for a in flags if flags[a][0]) == 1 and len(order) == 5
bh = rpc("getLatestBlockhash", [{"commitment": "finalized"}])["value"]; time.sleep(1.2)
msg = bytes([1, 0, 2]) + shortvec(len(order)) + b"".join(k(a) for a in order) + k(bh["blockhash"]) + shortvec(len(ixs))
for prog, accs, data in ixs:
    msg += bytes([order.index(prog)]) + shortvec(len(accs)) + bytes(order.index(a) for a, _, _ in accs) + shortvec(len(data)) + data
sig = sk.sign(msg).signature
raw = shortvec(1) + sig + msg; wire = base64.b64encode(raw).decode(); signature = b58e(sig)
print("built:", len(raw), "bytes | AC before", ac_before / 1e6, "| SOL before", sol_before)

sim = rpc("simulateTransaction", [wire, {"encoding": "base64", "sigVerify": True, "commitment": "confirmed", "accounts": {"encoding": "jsonParsed", "addresses": [TOKEN_ACCOUNT, SIGNER]}}])["value"]
print("SIMULATION err:", sim["err"], "| units", sim.get("unitsConsumed")); [print("   ", l) for l in (sim.get("logs") or [])]
assert sim["err"] is None, "simulation failed: nothing sent"
post = int(sim["accounts"][0]["data"]["parsed"]["info"]["tokenAmount"]["amount"]); sol_post = sim["accounts"][1]["lamports"]
print("simulated: burn", (ac_before - post) / 1e6, "AC | SOL change", sol_post - sol_before, "lamports")
assert ac_before - post == AMOUNT and sol_before - sol_post == 5000, "the simulation does not show exactly the bond and one signature fee"
if not LIVE: print("DRY: nothing sent"); sys.exit(0)

got = rpc("sendTransaction", [wire, {"encoding": "base64", "preflightCommitment": "confirmed", "maxRetries": 5}]); assert got == signature, got
print("SENT", signature)
for i in range(60):
    time.sleep(3); st = rpc("getSignatureStatuses", [[signature], {"searchTransactionHistory": True}])["value"][0]
    if st and st.get("confirmationStatus") == "finalized": print("STATUS finalized err", st["err"], "slot", st["slot"]); break
else: print("NOT FINALIZED YET: do not run this again; read the signature above with bond_check.py in a minute")

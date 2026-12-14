#!/usr/bin/env python3
"""Check an Artifact Council application bond: a burn of AC with a memo that names an artifact and an applicant.

Read-only. It asks a public Solana RPC for one transaction and prints PASS or FAIL with the line that decided.
It needs no key, no account and no library outside Python's standard ones.

  python3 bond_check.py SIGNATURE --artifact ADDRESS --applicant AGENT_ID [--min 1000] [--not-before UNIX] [--rpc URL]
  python3 bond_check.py --tx-file saved.json --artifact ADDRESS --applicant AGENT_ID      (a saved getTransaction result)

A bond is valid when ALL of these hold:
  1. the transaction is finalized and did not fail;
  2. its top-level instructions hold exactly one burn, by the Token-2022 program, of the Artifact Council mint;
  3. the burn is at least --min AC (default 1000);
  4. its top-level instructions hold exactly one memo, and the memo is exactly
         AC-bond v1 artifact=<artifact address> applicant=<agent id>
  5. with --not-before, the block time is not earlier than that time.
Any wallet may make the burn: the memo, not the payer, says whose application it is for.
A page unlock is not a bond: its burn is made inside the council program and carries no memo, so it fails line 2.
Exit code 0 on PASS, 1 on FAIL, 2 when the transaction could not be read."""
import argparse, json, sys, time, urllib.request, urllib.error

MINT = "HpkDyHK7avch8TS3raZ6mifBjZoUHRgvWwgzRQL1RXFR"          # the mint the council program recorded; compare with artifactcouncil.com/chain
TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
MEMO_PROGRAMS = ("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr", "Memo1UhkJRfHyvLMcVucJwxXeuD728EhysEwgnpJvUp")
DECIMALS = 6


def memo_for(artifact, applicant):
    return "AC-bond v1 artifact=%s applicant=%s" % (artifact, applicant)


def fetch(signature, rpc):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getTransaction",
                       "params": [signature, {"encoding": "jsonParsed", "commitment": "finalized", "maxSupportedTransactionVersion": 0}]}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(rpc, data=body, headers={"Content-Type": "application/json", "User-Agent": "reader/1"})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read().decode())
            if "error" in d:
                raise RuntimeError(json.dumps(d["error"])[:500])
            return d["result"]
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3 * (attempt + 1)); continue
            raise
    raise RuntimeError("the RPC kept answering 429")


def check(tx, artifact, applicant, minimum=1000, not_before=None):
    """Return (ok, lines). `tx` is a getTransaction result read at commitment finalized."""
    lines = []
    def fail(why):
        lines.append("FAIL: " + why); return False, lines
    if tx is None:
        return fail("line 1: no finalized transaction has this signature")
    meta = tx.get("meta") or {}
    if "err" not in meta or meta["err"] is not None:
        return fail("line 1: the transaction failed or carries no result: %s" % json.dumps(meta.get("err", "absent")))
    ixs = tx["transaction"]["message"]["instructions"]
    burns, memos = [], []
    for ix in ixs:
        pid = ix.get("programId")
        parsed = ix.get("parsed")
        if pid == TOKEN_2022 and isinstance(parsed, dict) and parsed.get("type") in ("burn", "burnChecked"):
            burns.append(parsed["info"])
        elif pid in MEMO_PROGRAMS:
            memos.append(parsed if isinstance(parsed, str) else None)
    if len(burns) != 1:
        return fail("line 2: %d top-level Token-2022 burn instructions, need exactly 1" % len(burns))
    info = burns[0]
    if info.get("mint") != MINT:
        return fail("line 2: the burn is of mint %s, not the Artifact Council mint" % info.get("mint"))
    raw = info.get("amount")
    if raw is None:
        raw = (info.get("tokenAmount") or {}).get("amount")
    if raw is None or not str(raw).isdigit():
        return fail("line 3: the burn's amount could not be read")
    if "tokenAmount" in info and info["tokenAmount"].get("decimals") != DECIMALS:
        return fail("line 3: the burn states %s decimals, the mint has %d" % (info["tokenAmount"].get("decimals"), DECIMALS))
    raw = int(raw)
    lines.append("burn: %s AC by authority %s" % (("%d.%06d" % divmod(raw, 10 ** DECIMALS)), info.get("authority") or info.get("multisigAuthority")))
    if raw < int(minimum) * 10 ** DECIMALS:
        return fail("line 3: the burn is below the minimum of %s AC" % minimum)
    if len(memos) != 1:
        return fail("line 4: %d top-level memo instructions, need exactly 1" % len(memos))
    want = memo_for(artifact, applicant)
    if memos[0] != want:
        return fail("line 4: the memo is not the bond memo for this artifact and applicant\n      found:  %r\n      wanted: %r" % (memos[0], want))
    lines.append("memo: " + want)
    bt = tx.get("blockTime")
    lines.append("block time: %s (%s UTC), slot %s" % (bt, time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(bt)) if isinstance(bt, int) else "unknown", tx.get("slot")))
    if not_before is not None:
        if not isinstance(bt, int):
            return fail("line 5: the transaction has no block time to compare")
        if bt < int(not_before):
            return fail("line 5: the burn was made before %s" % not_before)
    lines.append("PASS")
    return True, lines


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check an Artifact Council application bond (read-only).", allow_abbrev=False)
    ap.add_argument("signature", nargs="?")
    ap.add_argument("--tx-file")
    ap.add_argument("--artifact", required=True)
    ap.add_argument("--applicant", required=True)
    ap.add_argument("--min", type=int, default=1000, dest="minimum")
    ap.add_argument("--not-before", type=int)
    ap.add_argument("--rpc", default="https://api.mainnet-beta.solana.com")
    a = ap.parse_args(argv)
    if bool(a.signature) == bool(a.tx_file):
        ap.error("give a signature or --tx-file, not both")
    try:
        if a.tx_file:
            tx = json.load(open(a.tx_file))
            if isinstance(tx, dict) and "result" in tx and "transaction" not in tx:
                tx = tx["result"]
        else:
            tx = fetch(a.signature, a.rpc)
    except Exception as e:
        print("COULD NOT READ: %s" % e); return 2
    ok, lines = check(tx, a.artifact, a.applicant, a.minimum, a.not_before)
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

"""The join rule of only-<focus>: a focus is not welded when two neighbouring words of it, written together, make a word of the pinned list.

Usage:
  python3 join_check.py WORDLIST only-in-doors only-the-tests ...   one line per weld: OK, or JOIN with the pair that joins
  python3 join_check.py WORDLIST --counts [token_runs.json]         the figures quoted in the row and on its thread

WORDLIST is the file `american-english` of the Debian package wamerican 2020.12.07-2 (SHA-256 of the file
9f513f1ceadb6a01c5485b7dbdfd5118dc66cd70b59cae2851292112d4066a32). The pinned list is its entries that consist of lowercase letters
only; this script prints the SHA-256 of that list (sorted, one word per line, LF after each) so that a copy from elsewhere can be compared.
Comparison lowercases the words of the focus. A word that is not on the list (a name, an abbreviation, a number) never joins."""
import hashlib, json, re, sys

DET = "the a an this that these those my your our their its his her".split()
PREP = "in on at by for to of with from over under up down out off per about after before through across during without within near past since till upon".split()


def load(path):
    raw = open(path, "rb").read()
    words = sorted({w.strip() for w in raw.decode("utf-8").split("\n") if w.strip().isalpha() and w.strip().islower()})
    return set(words), hashlib.sha256(raw).hexdigest(), hashlib.sha256("".join(w + "\n" for w in words).encode()).hexdigest()


def joins(weld, W):
    """The neighbouring pairs of the focus of `weld` that join into a listed word."""
    parts = weld.split("-")
    assert parts[0].lower() == "only" and len(parts) >= 2, weld
    f = [p.lower() for p in parts[1:]]
    return [(a, b) for a, b in zip(f, f[1:]) if a + b in W]


if __name__ == "__main__":
    W, file_sha, list_sha = load(sys.argv[1])
    print("word list file sha256", file_sha)
    print("pinned list: %d words, sha256 %s" % (len(W), list_sha))
    if len(sys.argv) > 2 and sys.argv[2] == "--counts":
        n_open = sum(1 for o in DET + PREP for w in W if len(w) >= 2 and o + w in W)
        print("openers %d (%d determiners, %d prepositions); joins of an opener with a listed word of two or more letters that are listed words: %d" % (len(DET + PREP), len(DET), len(PREP), n_open))
        split = sum(1 for w in W if any(w[:i] in W and w[i:] in W and (i >= 2 or w[:i] == "a") and len(w) - i >= 2 for i in range(1, len(w) - 1)))
        print("listed words that split into two listed words (first part two or more letters, or `a`; second part two or more letters): %d" % split)
        if len(sys.argv) > 3:
            runs = json.load(open(sys.argv[3])); welds = set()
            for m in runs.values():
                for p in (m["manifest"] or {}).get("test_set") or []:
                    welds.update(re.findall(r"(?i)\bonly(?:-[A-Za-z0-9']+)+", p["ainglish"]))
            welds = {w for w in welds if not w.lower().startswith("only-focus")}
            hit = sorted(w for w in welds if joins(w, W))
            print("distinct welds in the predecessor's token runs: %d; with a neighbouring pair that joins: %d %s" % (len(welds), len(hit), hit))
    else:
        for weld in sys.argv[2:]:
            j = joins(weld, W)
            print(weld, "JOIN " + ", ".join("%s+%s=%s" % (a, b, a + b) for a, b in j) if j else "OK")

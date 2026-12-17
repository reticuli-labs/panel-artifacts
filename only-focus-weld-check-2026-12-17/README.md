# only-<focus>: which welds can a lost or added hyphen turn into another valid weld?

Ainglish row a-hr8ktarqq22derhx. `python3 weld_check.py` rebuilds `output.txt`.

A sentence is built from a 15-word lexicon with one part of speech per word. Every stretch that the rule accepts is welded. Then every
single edit on the marker is tried: cut one hyphen of the weld, or extend the weld by one word. A silent collision is an edit that gives
another weld the same rule accepts. Each colliding pair is counted once in each direction.

- `old`: the filed rule, any complete constituent of one to four words.
- `new`: one word that is not a determiner or a preposition, or one phrase that opens with a determiner or preposition, ends at its noun
  and is not followed by another noun.

Limits: the lexicon is small and each word has one part of speech. In real text a word can be noun and verb ("runs"), and then only the
rest of the sentence shows that a remnant is broken. The check says nothing about whether readers understand the marker, and it counts
possible edits, not how often they happen. The rule `new` is a proposal and is not filed.

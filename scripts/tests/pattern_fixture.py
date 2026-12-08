#!/usr/bin/env python3
"""Print a random valid Sendix gesture, for automation only (never log real patterns)."""
import secrets

rng = secrets.SystemRandom()

def valid(seq):
    if len(seq) < 6 or len(seq) > 9 or len(set(seq)) != len(seq):
        return False
    turns = 0
    previous = None
    for start, end in zip(seq, seq[1:]):
        dr, dc = end // 3 - start // 3, end % 3 - start % 3
        midpoint = (abs(dr) == 2 and (abs(dc) == 2 or dc == 0)) or (abs(dc) == 2 and dr == 0)
        if midpoint:
            middle = ((start // 3 + end // 3) // 2) * 3 + (start % 3 + end % 3) // 2
            if middle not in seq[:seq.index(end)]:
                return False
        direction = ((dr > 0) - (dr < 0), (dc > 0) - (dc < 0))
        if previous is not None and previous != direction:
            turns += 1
        previous = direction
    return turns >= 2

for _ in range(100000):
    seq = rng.sample(range(9), 8)
    if valid(seq):
        print('-'.join(map(str, seq)))
        break
else:
    raise RuntimeError('Cannot generate valid pattern')

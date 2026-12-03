#!/bin/sh
# Every merge variant tried, on the four query sets; the output is the sweep table of the results page.
cd "$(dirname "$0")"
for SET in "1x q" "10x q" "1x u" "10x u"; do
  python3 sim.py $SET cos \
    headgap:gap=0.05 headgap:gap=0.1 \
    strong:gap=0.05,tier=0 strong:gap=0.05,tier=1 \
    rrf:k=3 rrf:k=60 \
    rel:lam=0.5 rel:lam=0.5,head=1 \
    score:b=0.05,r=0.1 score:b=0.1,r=0.1 \
    headtieronly headtier \
    headw:b=0.02,rest=1 headw:b=0.03,rest=1 headw:b=0.04,rest=1 headw:b=0.05,rest=1 headw:b=0.07,rest=1 \
    headw:b=0.1,rest=1 headw:b=0.2,rest=1 headw:b=0.05 \
    any+base any+base:fh=0 any+headw:b=0.05,rest=1 any+headw:b=0.05,rest=1,fh=0
done

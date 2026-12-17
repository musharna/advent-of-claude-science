#!/bin/bash
# Audit T3 driver: ITS read vote, mismatches then same-project/species controls (true species first).
cd /home/mjarnold/advent-work/audit-2026-12-16/day14-dendrobium-labels
while read run lab called kind; do
  echo -n "$kind "; NSPOT=50000 HEAVY_RUN_MEM=4G heavy-run timeout 580 python3 its_vote.py $run $lab $called 2>&1 | tail -1
done <<'L'
SRR3932145 lituiflorum aphyllum MISMATCH
SRR31614518 chrysotoxum nobile MISMATCH
SRR32941076 gratiosissimum polyanthum MISMATCH
SRR32941110 stuposum christyanum MISMATCH
SRR32941095 moschatum fimbriatum MISMATCH
SRR39445555 devonianum officinale MISMATCH
SRR32941101 aphyllum lituiflorum CONTROL
SRR32941096 brymerianum nobile CONTROL
SRR32941099 chrysotoxum nobile CONTROL
SRR32941109 polyanthum gratiosissimum CONTROL
SRR32941113 christyanum stuposum CONTROL
SRR32941094 fimbriatum moschatum CONTROL
SRR32941089 devonianum officinale CONTROL
SRR3932142 nobile chrysotoxum CONTROL
SRR13389955 officinale devonianum CONTROL
SRR36843455 lituiflorum aphyllum CONTROL
SRR3932129 stuposum christyanum CONTROL
L

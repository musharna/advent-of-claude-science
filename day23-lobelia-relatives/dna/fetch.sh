#!/bin/bash
# First 14,000,000 bytes of read 1 of one run (or the whole file if smaller), from ENA.
# Run: mkdir -p fq; cut -f1 plants.tsv | xargs -P 4 -n 1 ./fetch.sh
r=$1
f=fq/$r.gz
[ -s "$f" ] && exit
read -r url size < <(awk -F'\t' -v r="$r" '$1 == r { split($2, a, ";"); split($3, b, ";"); for (i in a) if (a[i] ~ /_1.fastq.gz/) print a[i], b[i] }' urls.tsv)
[ -z "$url" ] && { echo "$r: no address in urls.tsv"; exit 1; }
[ "$size" -gt 14000000 ] && size=14000000
for _ in 1 2 3 4 5; do
  have=$(stat -c %s "$f.part" 2>/dev/null || echo 0)
  [ "$have" -ge "$size" ] && break
  curl -sf -m 200 -r "$have-$((size - 1))" "https://$url" >> "$f.part"
  sleep 2
done
[ "$(stat -c %s "$f.part")" = "$size" ] && mv "$f.part" "$f" || { echo "$r: incomplete"; exit 1; }

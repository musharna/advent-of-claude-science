"""Split the 48 unchecked strict rows into four lists for the label check. Run: python3 -I 02_split.py"""
import csv, os
H = os.path.expanduser('~/advent-work/')
rows = [r for r in csv.DictReader(open(H + 'probe-2026-12-21/white/matched_pairs_final.tsv'), delimiter='\t') if r['status'] == 'strict']
done = {l.split('\t')[0] for l in open(H + 'day21-white/fairness/sample10.tsv')}
todo = sorted((r for r in rows if r['bioproject'] not in done), key=lambda r: (r['bioproject'], r['species']))
for k in range(4):
    part = todo[k * 12:(k + 1) * 12]
    with open(H + f'day21-white/labels/todo{k + 1}.txt', 'w') as f:
        f.writelines(f"{r['bioproject']}\t{r['species']}\n" for r in part)
    print(k + 1, len(part), part[0]['bioproject'], '...', part[-1]['bioproject'])
print('total', len(todo))

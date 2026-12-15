#!/bin/bash
# Print BioProject title + description (first 300 chars) for given accessions.
for p in "$@"; do
  id=$(curl -s "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=bioproject&term=$p&retmode=json" | python3 -c "import json,sys; print(json.load(sys.stdin)['esearchresult']['idlist'][0])"); sleep 0.4
  curl -s "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=bioproject&id=$id&retmode=json" | python3 -c "
import json,sys; d=json.load(sys.stdin)['result']; r=d[d['uids'][0]]; print('$p', '|', r.get('project_title',''), '|', r.get('project_description','')[:300].replace('\n',' '))"; sleep 0.4
done

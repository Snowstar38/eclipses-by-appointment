# Cone searches (15") on VizieR for each run-91 star in variable-star and EB catalogues.
while IFS=, read sid ra dec g; do
  [ "$sid" = source_id ] && continue
  echo "##### Gaia DR3 $sid  ($ra, $dec)  G $g"
  for cat in B/vsx/vsx II/366/catalog J/ApJS/258/16/tess-ebs J/A+A/689/A178 I/358/veb I/358/vclassre J/AcA/52/397; do
    out=$(curl -s -m 60 "https://vizier.idia.ac.za/viz-bin/asu-tsv?-source=$cat&-c=$ra%20$dec&-c.rs=15&-out.max=5&-out.add=_r" | grep -v '^#' | grep -v '^\s*$')
    n=$(echo "$out" | sed -n '4,$p' | grep -c .)
    echo "== $cat: $n rows"; [ $n -gt 0 ] && echo "$out" | head -6 | cut -c1-260
  done
done < coords.csv

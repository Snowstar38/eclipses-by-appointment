#!/bin/sh
# Ask the SIMBAD mirror one small query a minute; once it answers, run the cones, repeating until no target is left in error.
for i in $(seq 1 100); do
  if curl -s -m 40 "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync?request=doQuery&lang=adql&format=csv&query=select%20top%201%20main_id%20from%20basic" | grep -q main_id; then
    echo "$(date +%T) up"; python simbad_cones.py 20; grep -q ERROR raw_simbad.json || { echo complete; exit 0; }
  else echo "$(date +%T) down"; fi
  sleep 45
done

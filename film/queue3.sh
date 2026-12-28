#!/bin/bash
# overnight queue of the feature-animation look: queue3.sh <list file>. Reads the list again for every shot, so it can be changed while running. Several workers may run side by side.
SCR=${FILM_SCR:-/tmp/claude-0/s/888709046656/scratchpad}; cd "$(dirname "$0")"; . $SCR/ve/bin/activate; export FILM_ASSETS=$SCR/pix PIX=1 FRDIR=fr3 SEGDIR=seg3 MINSTEP=2 CALM=3 SPP=${SPP:-2} SPPX=${SPPX:-3} SCALE=${SCALE:-.75}; mkdir -p $SCR/q3 $SCR/fr3 $SCR/seg3
while :; do
  [ -e $SCR/STOP3 ] && exit; got=
  for id in $(cat $1); do
    [ -e $SCR/fr3/$id/done ] && continue; exec 9> $SCR/q3/$id.lock; flock -n 9 || continue
    [ "$(tail -c 200 $SCR/q3/$id.fail 2>/dev/null | wc -l)" -ge 2 ] && continue
    got=1; python drive2.py $id seq > $SCR/q3/$id.log 2>&1; if [ -e $SCR/fr3/$id/done ]; then echo "$(date +%T) $id $(grep -h DONE $SCR/q3/$id.log)" >> $SCR/q3/progress.txt; else echo "$(date +%T) $id FAILED" >> $SCR/q3/progress.txt; echo x >> $SCR/q3/$id.fail; fi; break
  done
  [ -z "$got" ] && { [ -e $SCR/q3/end ] && exit; sleep 5; }
done

#!/bin/bash
# finishes every rendered shot of the overnight queue as soon as it is there: post3.sh <list file>
SCR=${FILM_SCR:-/tmp/claude-0/s/888709046656/scratchpad}; cd "$(dirname "$0")"; . $SCR/ve/bin/activate; export FILM_ASSETS=$SCR/pix PIX=1 FRDIR=fr3 SEGDIR=seg3 PROTO=1 PROCS=${PROCS:-2}
while :; do
  got=
  for id in $(cat $1); do
    [ -e $SCR/fr3/$id/done ] || continue; [ $SCR/seg3/$id.mp4 -nt $SCR/fr3/$id/done ] && continue; [ -e $SCR/q3/$id.pfail ] && continue
    got=1; nice -n 5 python post2.py $id > $SCR/q3/$id.post.log 2>&1 && touch $SCR/seg3/$id.mp4 || echo x > $SCR/q3/$id.pfail; echo "$(date +%T) post $id $(tail -1 $SCR/q3/$id.post.log | cut -c1-120)" >> $SCR/q3/progress.txt; break
  done
  [ -z "$got" ] && { n=0; for id in $(cat $1); do [ $SCR/seg3/$id.mp4 -nt $SCR/fr3/$id/done -o -e $SCR/q3/$id.pfail ] && [ -e $SCR/fr3/$id/done ] || n=1; done; [ $n = 0 ] && exit; sleep 8; }
done

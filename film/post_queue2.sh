#!/bin/bash
# finishing queue: encodes every shot whose frames are complete; PROCS workers; leaves when everything is there or STOP2 exists
SCR=${FILM_SCR:-/tmp/claude-0/s/888709046656/scratchpad}; cd "$(dirname "$0")"; . $SCR/ve/bin/activate; export FILM_ASSETS=$SCR/toon PROCS=${PROCS:-1}; mkdir -p $SCR/seg2 $SCR/q2
while :; do
  left=0
  for id in $(cat $SCR/q2_all.txt); do
    [ $SCR/seg2/$id.mp4 -nt $SCR/fr2/$id/done ] && continue; left=1; [ -e $SCR/fr2/$id/done ] || continue
    flock -n $SCR/q2/post_$id.lock nice python post2.py $id > $SCR/q2/post_$id.log 2>&1; echo "$(date +%T) post $id $(grep -h 'SEG\|Error' $SCR/q2/post_$id.log | tail -1)" >> $SCR/q2/progress.txt; [ -e $SCR/STOP2 ] && exit
  done
  [ $left = 0 ] && exit; [ -e $SCR/STOP2 ] && exit; sleep 20
done

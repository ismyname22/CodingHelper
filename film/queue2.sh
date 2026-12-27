#!/bin/bash
# resumable render queue: queue2.sh [ids...]; every shot is locked by flock, finished ones have fr2/<id>/done; touch $SCR/STOP2 stops after the current shot
SCR=${FILM_SCR:-/tmp/claude-0/s/888709046656/scratchpad}; cd "$(dirname "$0")"; . $SCR/ve/bin/activate; export FILM_ASSETS=$SCR/toon; mkdir -p $SCR/q2
for id in "$@"; do
  [ -e $SCR/STOP2 ] && exit; [ -e $SCR/fr2/$id/done ] && continue
  flock -n $SCR/q2/$id.lock python drive2.py $id seq > $SCR/q2/$id.log 2>&1; [ -e $SCR/fr2/$id/done ] && echo "$(date +%T) $id $(grep -h DONE $SCR/q2/$id.log)" >> $SCR/q2/progress.txt || { [ -s $SCR/q2/$id.log ] && echo "$(date +%T) $id not finished here" >> $SCR/q2/progress.txt; }
done

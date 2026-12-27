#!/bin/bash
# renders the 2D version: queue2d.sh [workers]; resumable, finished shots (seg2/<id>.mp4) are skipped, touch $SCR/STOP2 stops after the current shots
SCR=${FILM_SCR:-/tmp/claude-0/s/888709046656/scratchpad}; cd "$(dirname "$0")"; . $SCR/ve/bin/activate; export FILM_ASSETS=$SCR/toon SPP=${SPP:-1} THREADS=${THREADS:-2} SCR
tr ' ' '\n' < $SCR/q2_all.txt | grep . | xargs -P ${1:-2} -I{} sh -c '[ -e $SCR/STOP2 ] || [ -e $SCR/seg2/{}.mp4 ] || { python look2d.py {} seq > $SCR/q2/d_{}.log 2>&1; echo "$(date +%T) $(grep -h "^DONE\|^[A-Z][A-Za-z]*Error" $SCR/q2/d_{}.log | tail -1 | cut -c1-160)" >> $SCR/q2/progress2d.txt; }'

#!/bin/bash
# resumable render queue: render_all.sh [ids...]   (stops cleanly when $SCR/STOP exists)
SCR=/tmp/claude-0/s/888709046656/scratchpad; . $SCR/ve/bin/activate; cd "$(dirname "$0")"; export SPP=${SPP:-2} SPPX=${SPPX:-5}
ORDER=${@:-14 21a 21b 22a 22b 07b 19b 30b 27b 16b 18 04a 04b 05b 06 09a 09b 10a 10b 11a 11b 13a 15a 15b 16a 17a 17b 23a 23b 24a 24b 25 27a 28 29 30a 01 03a 03b 07a 08a 08b 08c 12a 12b 12c 05a 26 02 13b 19a 20}
for id in $ORDER; do
  [ -e $SCR/STOP ] && { echo STOPPED; exit; }
  [ -e $SCR/fr/$id/done ] && continue
  python shots.py $id seq > $SCR/fr_$id.log 2>&1; tail -1 $SCR/fr_$id.log; grep -q '^DONE' $SCR/fr_$id.log && touch $SCR/fr/$id/done
done; echo ALLDONE

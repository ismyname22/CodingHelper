#!/bin/bash
# resumable render queue: render_all.sh [ids...]   (stops cleanly when $SCR/STOP exists)
SCR=/tmp/claude-0/s/888709046656/scratchpad; . $SCR/ve/bin/activate; cd "$(dirname "$0")"; export SPP=${SPP:-2} SPPX=${SPPX:-5}
ORDER=${@:-05a 02 13b 26 20 07b 30b 18 04a 04b 05b 06 09a 09b 10a 10b 11a 11b 13a 14 15a 15b 16a 16b 17a 17b 19a 19b 21a 21b 22a 22b 23a 23b 24a 24b 25 27a 27b 28 29 30a 01 03a 03b 07a 08a 08b 08c 12a 12b 12c}
for id in $ORDER; do
  [ -e $SCR/STOP ] && { echo STOPPED; exit; }
  [ -e $SCR/fr/$id/done ] && continue
  python shots.py $id seq > $SCR/fr_$id.log 2>&1; tail -1 $SCR/fr_$id.log; grep -q '^DONE' $SCR/fr_$id.log && touch $SCR/fr/$id/done
done; echo ALLDONE

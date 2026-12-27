#!/bin/bash
# encodes every finished shot as soon as its frames are complete; stops when $SCR/STOP exists or all shots are encoded
SCR=/tmp/claude-0/s/888709046656/scratchpad; . $SCR/ve/bin/activate; cd "$(dirname "$0")"; mkdir -p $SCR/seg $SCR/rv; END=$((SECONDS + ${MAXS:-7000}))
while [ $SECONDS -lt $END ] && [ ! -e $SCR/STOP ]; do
  for d in $SCR/fr/*/done; do
    [ -e "$d" ] || continue; id=$(basename $(dirname $d))
    if [ ! -e $SCR/seg/$id.mp4 ] || [ $d -nt $SCR/seg/$id.mp4 ]; then PROCS=${PROCS:-2} nice -n 3 python post.py $id; bash $SCR/t/strip.sh $id $SCR/rv/$id.jpg 480 12; fi
  done; sleep 20
done

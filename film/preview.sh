#!/bin/bash
# usage: preview.sh id... ; three thumbnails per shot
. /tmp/claude-0/s/888709046656/scratchpad/ve/bin/activate; cd "$(dirname "$0")"
for id in "$@"; do
 fr=$(python - "$id" <<'P'
import re,sys
s=open('shots.py').read(); d=float(re.search(r"@shot\('%s', ([\d.]+)"%sys.argv[1],s).group(1))*24
print(','.join(str(max(1,int(d*k))) for k in (.12,.5,.88)))
P
)
 rm -f /tmp/claude-0/s/888709046656/scratchpad/st/${id}_*.png
 SCALE=${SCALE:-.5} SPP=${SPP:-5} timeout 200 python shots.py $id still $fr > /tmp/claude-0/s/888709046656/scratchpad/st/$id.log 2>&1 || { echo "FAIL $id"; grep -E "Error|line" /tmp/claude-0/s/888709046656/scratchpad/st/$id.log | grep -v CUEW | tail -4; }
done; echo PREVIEWDONE

#!/bin/bash
# usage: check.sh <workdir>; DRC and render the project board
S=$1;B=$(cd "$(dirname "$0")/.." && pwd);cd $S;
kicad-cli pcb drc --severity-all --format json -o $S/drc.json $B/quattro.kicad_pcb >/dev/null &
for s in top bottom;do kicad-cli pcb render --side $s --quality basic -w 2400 --height 1400 --zoom 1.6 --background opaque -o $S/$s.png $B/quattro.kicad_pcb >/dev/null & done;wait
python3 - $S <<'P'
import json,collections,re,sys
d=json.load(open(sys.argv[1]+'/drc.json'));print(collections.Counter(v['type'] for v in d['violations']),'unconnected',len(d['unconnected_items']))
for v in d['violations']:
    if v['type']!='solder_mask_bridge':print(v['type'],'|',' || '.join(re.sub(r' of |Footprint |PTH |Pad ',' ',i['description'])[:46]+' @%.1f,%.1f'%(i['pos']['x']-100,i['pos']['y']-46.66) for i in v['items']))
P

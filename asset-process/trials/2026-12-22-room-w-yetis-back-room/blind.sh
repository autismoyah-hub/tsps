#!/bin/sh
# blind.sh STAGE SEED [CONTROL]   one sheet of the line-up; the judge sees only judge/<code>.png
source E:/unified-scratch/night/room-w/env.sh
stage=$1; seed=$2; ctl=$3
if [ -z "$ctl" ]; then src=.; tag=ours; else src=controls/$ctl; tag=ctl-$ctl; fi
out=blind/$stage-s$seed-$tag
python $K lineup $src $out --seed $seed >/dev/null || exit 1
code=$(python -c "import random,string;print(''.join(random.choice(string.ascii_lowercase) for _ in range(7)))")
cp $out.png judge/$code.png
ours=$(python -c "import json;print(json.load(open('$out.key.json'))['ours'])")
echo "$stage $seed $tag place=$ours file=judge/$code.png"  | tee -a blind/key.txt

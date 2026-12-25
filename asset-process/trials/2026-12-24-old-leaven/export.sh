#!/bin/bash
# exports again: bash export.sh [names..] (all without names); then fight.json and its check
cd "$(dirname "$0")"; [ -f env.sh ] && . ./env.sh; : "${PY:=python}"; [ -n "$O" ] || { K="$(cd ../../kit && pwd)"; export PYTHONPATH="$K"; osrs() { "$PY" "$K/osrs.py" "$@" </dev/null; }; }; want() { [ -z "$ALL" ] && [[ " $LIST " != *" $1 "* ]] && return 1; [ -d "export/$1" ] && { mkdir -p old; mv "export/$1" "old/$1-$(date +%H%M%S)"; }; return 0; }; LIST="$*"; [ -z "$LIST" ] && ALL=1; mkdir -p export
want boss && osrs export boss export/boss --npc 50200 --seq 50200 --model 1005000 2>&1 | tail -1
want boss-low && osrs export boss/low export/boss-low --name leaven-baked --npc 50201 --seq 50300 --model 1005100 2>&1 | tail -1
want nobody && osrs export boss/nobody export/nobody --name leaven-asleep --npc 50202 --seq 50350 --model 1005200 2>&1 | tail -1
i=0; for e in knead lob prove steam gush slices; do want $e && osrs export effects/$e export/$e --spot $((50200+i*10)) --seq $((50400+i*10)) --model $((1006000+i*10)) 2>&1 | tail -1; i=$((i+1)); done
want lair && osrs export lair export/lair --states --object 63400 --model 1008000 --seq 50500 2>&1 | tail -3
[ -d drop ] && want drop && osrs export drop export/drop --item 50200 --model 1010000 2>&1 | tail -1
[ -d pet ] && want pet && osrs export pet export/pet --npc 50203 --item 50210 --seq 50600 --model 1011000 2>&1 | tail -1
"$PY" export_src/make_fight.py; osrs encounter check export

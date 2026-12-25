# look.sh NAME [views]
. ./env.sh; o run build.py 2>&1 | tail -4; o scenery ensemble . --views ${2:-behind,diagonal,side,wide} --big none 2>&1 | grep -v "^ *$" | tail -6 | cut -c1-300; cp room.png look/$1.png; date

# Old School RuneScape style assets: how to make them

One method, a chapter for every kind of asset, worked examples, and one tool that draws your work in the game's own light beside Jagex's.
**Beta.** Work on it goes on. It holds everything needed to run it, the files of Old School RuneScape (cache revision 239, in `game/`) and pictures and pieces of the game's models for comparison among them: those are Jagex's, not ours.

Only this folder, without the rest of the server's repository (about 550 MB to fetch, as much again on the disk, two to five minutes):

    git clone --depth 1 --filter=blob:none --sparse --single-branch --branch asset-process https://github.com/autismoyah-hub/tsps.git tsps-assets
    cd tsps-assets
    git sparse-checkout set asset-process
    cd asset-process

You need 64-bit Windows, Python 3.11 or newer, about 4 GB of disk, and Node.js if you make fights. If you have just installed one of them, open a new PowerShell window: the old one does not find it. In PowerShell, in this folder (the first line says where the kit draws, for this window; without it that is a folder in your home, one for all copies):

    $env:OSRSKIT_SCRATCH = "$PWD/../osrs-scratch"
    python -m venv ../osrs-venv
    ../osrs-venv/Scripts/python.exe -m pip install -r kit/requirements.txt
    ../osrs-venv/Scripts/python.exe kit/osrs.py game C:/osrs/cache239
    ../osrs-venv/Scripts/python.exe kit/osrs.py doctor

`game` unpacks the game's own files (220 MB) from `game/` in this folder; nothing is fetched. `doctor` says if anything is missing.

First try, in a folder of your own:

    mkdir C:/osrs/work
    ../osrs-venv/Scripts/python.exe kit/osrs.py study 11,2805 C:/osrs/work/study.png
    Copy-Item -Recurse examples/cairnback C:/osrs/work/cairnback
    ../osrs-venv/Scripts/python.exe kit/osrs.py build C:/osrs/work/cairnback
    ../osrs-venv/Scripts/python.exe kit/osrs.py board C:/osrs/work/cairnback --out C:/osrs/work/board.png

Then read START.md, or give it to an AI agent: "Read START.md here and follow it. Make ..."

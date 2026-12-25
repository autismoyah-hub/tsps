You are testing whether a repository is enough. The owner of these machines wants to see one agent, on this PC (MSI), make Old School RuneScape style assets of EVERY kind with nothing but what is in one repository, and whatever dependencies it can fetch online itself.

**The repository:** `git clone --single-branch --branch asset/kit https://github.com/OWNER/REPOSITORY.git C:/work/asset-test/kit` (private; this machine's git is signed in). Begin at its README.md, then START.md, and follow them. That is your only source. Read no other branch of that repository, no other folder on this PC, no memory files, no earlier chat, no other agent's work; the public web only for dependencies, the game's files as the README says, and the game's public wiki. What the repository does not tell you is a fault of the repository, and I want to know it.

**Make one small corner of the game, of your own idea, in which all of these belong together**, original, not copied from the examples in the repository:
1. a creature that lives there, with all its movements
2. a boss with his whole fight: two forms, beginning, three or four attacks each with an answer, end; made to be BELIEVED (METHOD.md, step 1), with both fight films and the files a server needs
3. his pet
4. a person who belongs there, with a talking head
5. a set of plate or leather for a man and a woman, with inventory pictures
6. a robe or other cloth for both, with inventory pictures
7. a weapon to hold, with its inventory picture
8. a new movement for the player: the weapon's special attack, or an emote
9. an object or machine that moves
10. a place or room (the boss's place may be a real corner of the game's map; this one is built)
11. an effect: something thrown, its hit, and a mark on the floor
12. a screen: a window or a boss's health display
There may be a reason to change the order; there is none to leave one out. Better all twelve plain and sound than six fine ones: have every one standing in a simple form in the first third of your time, look at each beside real ones as the text says, then make the weakest better. You have about ten hours. Read the clock (`date`), never guess it.

**Judges:** small fresh agents of your own as `craft/blind.md` says (models opus and fable; one sheet each, under names that say nothing, never told what is ours), at most 160 in all; no other helpers. Before every count write down what you expect. A judge's pass means "ready to be shown". Only the owner accepts.

**This PC is shared.** Another team's fleet works on it and comes first: its folder is `C:/work/fleet`; never read, change or stop anything of theirs. Work only in `C:/work/asset-test` (and the folder the README names for the game's files). Start nothing heavy while less than 7 GB of memory can be had: `powershell -c "[math]::Round((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB,1)"`; set `OSRSKIT_LIMIT=1`; one drawing job at a time. Stop processes only by their number and only your own. Shell calls end after two minutes: longer ones go to the background. Use this PC's Claude subscription only: no paid service, no image service, nothing bought. Nothing is made public.

**Keep from the first minute:** `stumbles.md`: the time, what you were trying to do, what the text said or failed to say, what you did instead, minutes lost; also every place where you had to open the kit's code to go on. The first part of it is the setting up: how long from the clone to the first picture, and everything that did not go as the README says. `ideas.md`: ideas thrown away and why. `notes.md`: one line a round.

**Hand over** in `C:/work/asset-test/corner`: README.md (what the corner is in three sentences, what to look at first, a table of the twelve with how each did beside real ones and what is weak), one folder a piece as the text describes it with the script that makes it, `overview.png` (all twelve on one sheet), the films, `judges.csv`, `stumbles.md`, `ideas.md`, `notes.md`. Then put exactly that folder on a branch of its own in the same private repository, so that it can be seen from another PC: in `C:/work/asset-test` make a new repository holding only `corner/` (no scratch, no files of the game's, nothing over 40 MB, no names or paths of people), and `git push https://github.com/OWNER/REPOSITORY.git HEAD:refs/heads/trial/msi-corner`. Never push to `main` or to any other branch, and never force.

Last message under 350 words: what the corner is, the twelve in a table with their numbers beside those of real ones, what is weak, what was not checked, how long the setting up took, the ten worst stumbles.

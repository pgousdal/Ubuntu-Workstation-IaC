# BBS development

M1.7 is a workstation/client workflow, not a BBS deployment. The
`bbs-developer` profile composes `developer`, the existing `networking` profile,
`bbs-terminal`, `bbs-art`, and `retro-debugging`. It does not install Amiga/C64
compilers or any BBS server.

Use Moebius for modern graphical ANSI art, SyncTERM for classic compatibility,
NetRunner as the alternative client, Durdraw over a terminal/SSH workflow, and
PabloDraw when its classic/RIPscrip workflow is specifically needed. Tests are
local and deterministic; provisioning never connects, transfers, opens a serial
device, imports a phonebook, or starts a GUI.

Door interfaces commonly exchange `DOOR.SYS`, `DOOR32.SYS`, `DORINFOx.DEF`, or
`CHAIN.TXT`. Modern doors can also use inherited stdio or local sockets. The
original files under `examples/bbs/door-formats` document shapes only; M1.7 does
not deploy doors or add vendor-specific automation.

Future project environments may run Synchronet, Mystic, Enigma, Talisman,
WWIV, or another server. None is host-installed by this milestone.

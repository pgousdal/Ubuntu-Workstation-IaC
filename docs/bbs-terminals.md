# BBS terminal clients

## Installation audit

SyncTERM 1.9rc4 is GPL-2.0-or-later software from Synchronet's authoritative
upstream at exact commit `8a7c110b1d7c044b8b30a2e24db12f78cb2a2082` (the
`syncterm-1.9rc4` tag). Linux is built from that pinned source into
`~/.local/share/ubuntu-workstation-iac/bbs-terminal`; `syncterm` is linked into
the user bin directory. The immutable git commit is the provenance boundary;
there is no downloaded binary checksum. Present mode preserves an existing
command and all configuration.

NetRunner 2.00 beta 21 is closed-source freeware distributed by Mystic. The
official download page uses mutable artifacts and publishes no authoritative
checksum or source. It is therefore a disabled optional local-artifact contract:
the user must supply the official Linux archive and its SHA-256. No mirror or
fork is substituted, and its existing directory/phonebook remains untouched.

## Verified capability matrix

| Client | ANSI/CP437 | PETSCII | ATASCII | UTF-8 | Telnet | RLogin | SSH | RAW TCP | Serial |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SyncTERM 1.9rc4 | yes | yes | yes | not verified | yes | yes | yes | yes | yes |
| NetRunner 2.00b21 | yes | no | no | not verified | yes | yes | yes | not verified | not verified |

| Client | XModem | YModem | ZModem | RIP/RIPscrip |
|---|---:|---:|---:|---:|
| SyncTERM 1.9rc4 | yes | yes | yes | yes (v1.54) |
| NetRunner 2.00b21 | no | no | yes | no |

SyncTERM also supports multiple terminal modes/dimensions, including BBS ANSI,
40-column Commodore/Atari-oriented modes, and 80-column modes. The project
recognizes 80x25, 80x50, and relevant 40-column layouts without forcing a
single canvas size. Serial support is metadata only: verification never opens
`/dev/tty*`. Capability checks do not prove full emulator correctness; use the
clients manually against a controlled local/project BBS.

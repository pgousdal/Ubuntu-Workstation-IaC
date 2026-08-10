# Textmode art

Moebius 1.0.29 (Apache-2.0, Blocktronics) is the preferred graphical editor.
Its official Debian artifact lacks a published checksum, so automation uses a
disabled local-artifact contract. PabloDraw 3.3.14-beta (MIT) remains a desired
manual compatibility editor: upstream publishes Linux/.NET 9 assets but no
authoritative checksum; future automation reuses the `dotnet` owner. Durdraw
0.29.0 (BSD-3-Clause) is installed as an isolated uv tool and never into system
Python. No role starts an editor or overwrites settings.

| Format/capability | Moebius | PabloDraw | Durdraw | SyncTERM | NetRunner |
|---|---:|---:|---:|---:|---:|
| ANSI | yes | yes | yes | yes | yes |
| ASCII | yes | yes | yes | yes | yes |
| CP437 | yes | yes | yes | yes | yes |
| SAUCE | yes | yes | yes | no | no |
| XBin | yes | yes | no | no | no |
| PETSCII | no | no | no | yes | no |
| ATASCII | no | no | no | yes | no |
| RIP/RIPscrip | no | yes | no | yes (rendering) | no |
| Unicode text | no | no | yes | not verified | not verified |
| Animation editing | no | no | yes | playback/pacing | not verified |

XBin remains editor-owned; M1.7 does not add a converter. PETSCII reuses the
`c64-dev` ownership where conversion is needed. ATASCII is awareness and client
testing only. RIP is a PabloDraw manual workflow; no abandoned renderer is
installed. Fonts remain application-shipped or separately obtained from an
authoritative open-font source—no ROM font dumps are committed and desktop font
defaults are never changed.

The validator checks CP437 decoding, bounded escape-sequence boundaries, byte
width, line count, and exclusion of a trailing SAUCE record. It is deliberately
not a terminal emulator. Run `make bbs-art-check` and `make bbs-art-info`.

# Aminet releases

Aminet uses its official anonymous FTP workflow at `main.aminet.net/new`; the
configured uploader email is the anonymous password and is passed only through
Python `ftplib`, never a command line. The publisher uploads an archive and its
matching `.readme`, then atomically records success. It has no delete or rename
operation and tests use a fake FTP object.

The official upload page was rechecked for M1.10 on 2026-08-11. Its web form is
under maintenance and it directs uploaders to FTP, so the existing `/new`
workflow remains the authoritative automated target. No real upload was made.

Names are at most 30 characters including suffix and contain only letters,
digits, dot, underscore, or hyphen. Archive and readme basename/case must match.
LhA (`.lha`) is preferred; ZIP, self-extracting LhA, ADF, and ADZ are modeled;
DMS is rejected. Versions belong in the readme, not routinely in filenames.

`scripts/aminet.py` generates, inspects, and validates LF-only readmes. It
requires `Short`, `Uploader`, `Author`, `Type`, `Version`, and `Architecture`,
allows `Requires`, `Replaces`, and `Distribution`, requires a blank line before
the body, and limits lines to 78 characters. Supported architecture values are
`m68k-amigaos`, `ppc-amigaos`, `ppc-morphos`, `i386-aros`, and `generic`.
`Type` is explicit and is never guessed.

Before upload the release helper verifies filenames, pairing, metadata,
canonical version, category, architecture, LhA readability, safe paths,
checksums, and absence of secret/proprietary material. For an update, reuse the
same filename as Aminet prefers. Use `Replaces` when replacing a differently
named older upload; no previous file is deleted directly.

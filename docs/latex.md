# LaTeX and documentation

The `latex` module installs Ubuntu's curated `texlive`, `texlive-latex-extra`, `texlive-fonts-recommended`, `texlive-bibtex-extra`, `biber`, and `latexmk` packages. It provides pdfLaTeX, XeLaTeX, LuaLaTeX, BibTeX, Biber, and latexmk without the multi-gigabyte `texlive-full` default.

Ubuntu owns the TeX tree. Provisioning never overwrites `~/texmf`, installs arbitrary CTAN packages, changes viewers, or uses `tlmgr` to mutate the distro-managed installation. Avoid mixing upstream system-wide `tlmgr` management with Ubuntu TeX Live.

The `documentation` profile composes `base`, `latex`, and its existing Pandoc, Graphviz, PlantUML, and Doxygen role. It does not pull developer, Android, AI, retro, or virtualization capabilities. Quarto and larger publishing suites remain outside this slice.

Build the redistributable example with `make -C examples/latex/basic-document`; output is always `build/document.pdf` and is ignored by Git.

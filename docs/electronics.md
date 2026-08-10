# Electronics module

`electronics` installs KiCad, official distribution libraries, and ngspice from
Ubuntu. The optional 3D package is large; gerbv is optional. KiCad archive major
versions may differ between Ubuntu 24.04 and 26.04 and are intentionally not
forced to match. Existing KiCad configuration and project libraries are never
changed. Qucs-S is disabled because no common authoritative archive channel was
audited; install it manually from official upstream guidance if needed and use
ngspice as its simulator. Embedded compilers, programmers, Arduino CLI, and
serial tools remain owned by `embedded`. The divider fixture demonstrates safe
batch simulation.

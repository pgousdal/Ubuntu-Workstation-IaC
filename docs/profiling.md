# Profiling

`profiling` depends on `debugging`. It installs `linux-tools-common` and heaptrack; Hotspot is optional. Valgrind already supplies Callgrind and Massif, base owns hyperfine, and binutils supplies gprof. FlameGraph is disabled until an authoritative Brendan Gregg commit is configured.

The role reads `/proc/sys/kernel/perf_event_paranoid` for diagnostics only. Kernel-matched `linux-tools-$(uname -r)` may still be needed on a real host. Provisioning never lowers perf restrictions or writes sysctl configuration, and doctor never records a profile.

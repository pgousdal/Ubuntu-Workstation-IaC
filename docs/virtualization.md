# Virtualization

M1.8 installs VirtualBox from Ubuntu's official archive on amd64. Ubuntu 24.04 (`noble`) and Ubuntu 26.04 (`resolute`) use their release archive package; the project does not claim Oracle's APT repository supports 26.04 and does not use Oracle's generic DEB as a compatibility guess.

Provisioning never inventories, creates, starts, stops, imports, exports, modifies, or deletes VMs, disks, snapshots, media, or networking. Existing VirtualBox configuration and VM storage are user-owned data and are not backed up by this repository.

The role may append the resolved workstation user to `vboxusers`; unrelated memberships are preserved and a new login may be required. This supports ordinary VirtualBox device workflows but does not grant raw-device access. USB passthrough remains optional and may require the separately licensed Extension Pack.

Secure Boot is never disabled or changed. `mokutil --sb-state` and `/sys/module/vboxdrv` are read-only diagnostics. If Secure Boot is enabled and `vboxdrv` is unavailable, the user may need to follow Ubuntu's manual MOK/module-signing process and reboot. The project does not create signing keys or enroll a MOK.

The Extension Pack is disabled by default, is never downloaded, and no license is accepted. A future/manual opt-in must use Oracle's authoritative artifact, exactly match the installed VirtualBox version, and verify an official checksum. Disabled is a healthy state.

Use `VBoxManage --version`, `mokutil --sb-state`, and `test -d /sys/module/vboxdrv` for diagnostics. KVM/libvirt and VM orchestration are deliberately outside M1.8.

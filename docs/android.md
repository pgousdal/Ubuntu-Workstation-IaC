# Android command-line development

Apply with `make module MODULE=android`; inspect first with `make module-plan
MODULE=android`. The module depends on `java`, and therefore uses the existing
mise-managed Temurin Java 21 environment. It does not install another JDK.

The SDK lives at `$HOME/.local/share/android-sdk`. The managed Bash block sets
`ANDROID_HOME`, `ANDROID_SDK_ROOT`, and paths for platform and command-line
tools without replacing other shell configuration. The pinned Google archive
is command-line tools build 15859902 with its published SHA-256. The configured
stable target is Android 16/API 36 with Build Tools 36.0.0.

`android_accept_licenses` defaults to false. In that state adb, fastboot,
sdkmanager, and avdmanager are installed, while platform/build-tools packages
are reported as pending. Setting it true is explicit consent for the role to
feed acceptance to Google's documented license command and then install the
declarative package list. Emulator and Android Studio both default off; no AVD
is ever created unless a future explicit implementation is added. Studio is a
documented opt-in flag only in M1.3.

Device access is not broadened by this module: no udev rule is installed. Use
Ubuntu's `plugdev`/vendor guidance and narrowly scoped vendor rules when a real
device needs access. Doctor never probes a device. Both supported Ubuntu
releases use the same OS-independent amd64 Google archive; hardware emulator
support remains a real-machine check.

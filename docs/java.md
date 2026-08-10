# Java

Java uses mise's documented `java@temurin-21` identifier. SDKMAN is excluded to
avoid a second overlapping runtime manager. Maven and Gradle are also pinned
and managed by mise rather than Ubuntu's development packages.

The module depends only on `mise-runtime`, not the legacy Python/Node
`toolchains` payload. This keeps Java focused while existing M0 profiles retain
their original effective environment.

Apply with `make module MODULE=java`. Mise shell activation resolves java,
javac, mvn, Gradle, and `JAVA_HOME`; no JDK path is written to `.bashrc` or
`/etc/profile.d`. Project-local mise configuration remains supported. Temurin's
Linux x64 artifacts are release-independent for Ubuntu 24.04/26.04, with
download integrity delegated to mise and upstream. Recommended Open VSX editor
integration is Red Hat Java language support plus Maven/Gradle tooling where
available. Compile smoke: `javac Hello.java` in
`examples/languages/java-hello`.

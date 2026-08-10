# Security development

`security-dev` is defensive engineering only: Gitleaks, Trivy, Semgrep, Syft, Grype, and Cosign. Versioned binaries use official upstream release URLs and the shared external-binary/checksum policy. Semgrep lives in a dedicated uv environment. Provisioning and doctor perform version checks only: no repository/image scan, vulnerability database refresh, key generation, signing, OIDC, or network authentication occurs.

Exploit frameworks, password crackers, phishing, credential harvesting, persistence, and offensive bundles are outside scope. `make security-check` is an explicit, non-destructive local Gitleaks invocation.

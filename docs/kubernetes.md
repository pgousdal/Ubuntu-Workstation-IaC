# Kubernetes clients

`make module MODULE=kubernetes` installs kubectl 1.36.0 from `dl.k8s.io`, Helm
4.2.0 from Helm's official channel, k9s 0.50.18, kubectx/kubens 0.9.5, and
optional stern 1.33.1 from their upstream releases. kind and minikube default
off and, if enabled, install binaries only.

Provisioning never reads or writes `$HOME/.kube/config`, creates a context,
starts a cluster, or contacts a Kubernetes API. Verification uses client-only
version commands. Doctor may report only kubeconfig presence and a redacted
context count; credentials and context contents remain private. The generic
amd64 artifacts are equally applicable to Ubuntu 24.04 and 26.04.

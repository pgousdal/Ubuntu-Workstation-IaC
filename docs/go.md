# Go

Go is pinned and installed through the minimal `mise-runtime` prerequisite. It
does not pull the legacy Python/Node `toolchains` payload or own
`/usr/local/go`. Apply with `make module MODULE=go`; project-local `mise.toml`
versions continue to override the global default.

The typed registry pins gopls, Delve, staticcheck, gofumpt, and optional
golangci-lint to authoritative Go module paths. Provisioning runs only explicit
`go install module@version` operations as the workstation user; `@latest` is
forbidden. Both Ubuntu releases use the same upstream Linux amd64 backend and
do not depend on a release codename. Recommended VSCodium integration is the Go
extension using gopls. Build smoke: `go build` in
`examples/languages/go-hello`.

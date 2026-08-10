# Infrastructure as Code

The `iac` module installs OpenTofu 1.12.1, tflint 0.59.1, and terraform-docs
0.20.0 from official upstream release artifacts. `tofu` is the default engine.
Terraform, Packer, Terragrunt, and Checkov default off; OpenTofu is never aliased
to `terraform`. Terraform and Packer remain separate HashiCorp products whose
current BUSL licensing should be reviewed before opt-in.

The role installs CLIs only. It never creates credentials, modifies
`.terraformrc`, reads Terraform state, runs init, plan, or apply, or contacts a
cloud. OS-independent amd64 binaries support Ubuntu 24.04 and 26.04. Missing
artifact hashes remain visible under development policy and block strict
checksum release mode.

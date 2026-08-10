# .NET

The module installs the .NET 10 SDK line from Ubuntu's official archive. This
is the current Microsoft-documented channel: Canonical publishes .NET for
Ubuntu 24.04 and 26.04, and Microsoft's package feed contains no .NET packages
for either release. No codename substitution or unofficial repository is used.
.NET 10 is LTS and is suitable for new development.

Apply with `make module MODULE=dotnet`; verify with `dotnet --info` and
`dotnet --list-sdks`. `present` preserves any working SDK and does not remove
older or replace newer SDKs. No global dotnet tools are installed. Recommended
VSCodium integration is an Open VSX C# language extension compatible with the
host SDK.

Standard Godot is independent of .NET. Selecting this module provides a host
SDK for C# workflows, but the community GodotSharp Flatpak's integration with a
host SDK is not guaranteed. Build smoke: `dotnet build` in
`examples/languages/dotnet-hello`.

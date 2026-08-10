# CAD module

`cad` installs FreeCAD and OpenSCAD from the official Ubuntu archive on 24.04
and 26.04. SolveSpace and LibreCAD are optional because archive availability and
desktop maturity may vary. No PPA, Flatpak, MIME default, or user configuration
is managed. FreeCAD handles `.FCStd` and STEP workflows; OpenSCAD handles `.scad`
and STL generation; DXF and SVG are exchange formats. Validate with
`make verify-module MODULE=cad`; verification never launches a GUI.

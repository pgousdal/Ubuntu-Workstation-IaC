# Dialogic (per Godot project)

Dialogic is a Godot dialog add-on and is **project-scoped**: it is installed
inside one selected Godot project, not globally.

## Install Dialogic into a Godot project

1. Download a versioned Dialogic ZIP from the official Dialogic releases.
2. Place it under `files/godot-addons/` (gitignored).
3. Configure in `group_vars/all.yml`:

   ```yaml
   dialogic_install: true
   dialogic_archive: dialogic_2_x.zip          # filename under files/godot-addons/
   dialogic_project_path: /home/you/projects/my-game   # absolute Godot project path
   ```

4. Run the relevant profile:

   ```bash
   make profile PROFILE=gamedev
   ```

The add-on is extracted into `<project>/addons/`. Repeat for each project that
needs it by changing `dialogic_project_path` (and the archive) and re-running.
Nothing is installed when `dialogic_install` is false (default).
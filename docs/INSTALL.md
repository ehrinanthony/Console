# Installation

The supported binary package is Windows x64. REAPER 7.x is the development target.
macOS/Linux native-menu binaries are not included.

## Standard and portable installations

Extract the release ZIP first. Close all REAPER instances and run `Install Console.cmd`.
The default destination is `%APPDATA%\REAPER`. A portable install can pass its
resource directory to `Install Console.ps1 -ResourcePath "D:\PortableREAPER"`.
The installer validates every manifest entry before copying, backs up replaced
files under `Scripts/Ehrin Stage Mixer/Backups`, and verifies installed hashes.

After installation, open REAPER's Action List and load
`Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua` from the resource directory.
Run the Console action; optionally assign your preferred shortcut. Ctrl+M is a
suggestion, not an automatic replacement for an existing keyboard assignment.

## Lua installer

`Install Ehrin Stage Mixer.lua` is the legacy in-REAPER installer. It registers
the action and supports first-time installation. If a loaded native extension
needs updating, it stops before changing files and directs you to the closed-REAPER
installer. A restart is needed after first installing native extensions.

## Updating and reverting

Close REAPER before updates. The Windows installer prints the backup location.
To revert, close REAPER and copy the needed files from that backup to their original
relative paths under the resource folder. New files that had no previous version
are listed as such in the install log. Existing projects and preferences are not
changed by the installer.

## Troubleshooting

- Missing native-menu API: confirm the two DLLs are in the correct resource folder's
  `UserPlugins` directory, then restart REAPER.
- Missing panels/modules: extract the entire release and rerun the installer;
  do not copy only the main Lua script.
- 80 mode produces no EQ/compression change: its managed DSP is currently a placeholder.
- Mode switching is unavailable during playback: stop playback first.

# Installation

REAPER 7.x is the development target. Choose the native ZIP for your operating system for Tape and shared Bleed. The optional JSFX configuration archive omits the shared deck.

## macOS universal and Linux x64

Extract the native ZIP. Close REAPER and run `bash "Install Console.sh"` from the extracted directory. The installer verifies the payload and saves replaced files under Console Archives in the REAPER resource directory. Set REAPER_RESOURCE_PATH and CONSOLE_CLAP_PATH for custom installations. Old JSFX files stay in place on these platforms. Start a fresh project and keep Tape instances in the same host process.

Load `Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua` from the Action List. Install js_ReaScriptAPI separately for window maximization. The portable menus are used on these platforms. Linux needs X11 or XWayland. macOS builds are ad hoc signed and lack Apple notarization, so Gatekeeper may block downloaded copies.

## Windows x64

### Standard and portable installations

Extract the release ZIP first. Close all REAPER instances and run `Install Console.cmd`.
The default destination is `%APPDATA%\REAPER`. A portable install can pass its
resource directory to `Install Console.ps1 -ResourcePath "D:\PortableREAPER"`.
The installer validates every manifest entry before copying, backs up replaced
files under `Scripts/Ehrin Stage Mixer/Backups`, and verifies installed hashes.

After installation, open REAPER's Action List and load
`Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua` from the resource directory.
Run the Console action; optionally assign your preferred shortcut. Ctrl+M is a
suggestion, not an automatic replacement for an existing keyboard assignment.

## Windows plugins and upgrades

The installer copies ConsoleFX.clap and ConsoleTape.clap into
`%LOCALAPPDATA%\Programs\Common\CLAP`. A custom CLAP directory can be passed
with `-ClapPath` if REAPER scans that directory. The resource path and plugin
path are independent. After verification, the installer deletes the 89 managed
JSFX under Effects/Ehrin without backing them up. Other effects and earlier
archives remain in place. Back up old JSFX first if you still need them.

## Cross-platform JSFX

Import Console-7.0-Cross-Platform.ReaperConfigZip from REAPER preferences,
then load the mixer action. It includes 88 JSFX, with Silky and Vintage Exciter.
The shared Tape page and CLAP integration are omitted. Importing does not delete
old files. Use a separate resource folder for each edition. Projects retain
their original effect IDs.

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

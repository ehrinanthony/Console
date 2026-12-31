# Console native builds

The mixer strips and expanded Tape deck use the same Lua modules and artwork on every platform. ConsoleFX embeds 78 original panel drawing programs in a shared C++ editor with WDL LICE, Lato and stb_truetype. The other ten processors and the standalone Tape insert use REAPER's generic controls, whose styling depends on the host. The native windows implement Win32, Cocoa and X11 input and display. Device scale, window decorations and host menus depend on the OS.

The audio path uses C++ on all platforms. Tape sends its direct signal to adjacent slots via the same in-process shared buffers on every platform. Keep instances in one host process. Bleed requires one additional block of delay. A larger block increases monitoring latency. The portable WDL interpreter on macOS and Linux runs the display programs on the UI thread. It does not process audio.

## Build and verify

The workflow in .github/workflows/native.yml runs on push, pull request and manual dispatch. Each successful job uploads its own native ZIP. No public release is created. Extract the inner ZIP before installing. The JSFX ReaperConfigZip is a separate compatibility edition and omits the shared Tape deck.

For local builds, close REAPER and use Python 3.12 with NumPy. Check out the three revisions pinned in the workflow under .cache/clap-sdk, .cache/fxwdl and .cache/stb. Use a fresh cache after changing WDL. Windows requires Zig 0.14.1. macOS requires Xcode command line tools. Linux requires Clang, libX11 development headers and a display or Xvfb.

    python -X utf8 native-platform/build.py
    python -X utf8 native-platform/smoke.py
    python -X utf8 native-platform/package.py

The Windows job updates Package/CLAP and the release manifest. Unix packaging reads the complete scripts and substitutes platform installation notes. Linux CI builds on Ubuntu 22.04. macOS builds both x86_64 and arm64, verifies both slices with lipo and uses an ad hoc signature. The Mac smoke test runs the runner's native architecture. Public distribution on macOS will need Developer ID signing and notarization for normal Gatekeeper acceptance.

Smoke tests load each library, initialize all processors, embed and resize the custom windows at 1920 × 1080, 1366 × 768 and 1280 × 720 and check audio, including Bleed on and off in reverse track processing order. These checks cannot prove pixel identity or real-time audio performance. Before release, verify actual controls, redraws and audio in REAPER on each OS. For Windows portable REAPER captures see native-fx/preview.lua. The comparison reports exact differences against JSFX and checks a 4% changed-pixel budget with the shared font. Use --legacy-gdi for the older strict GDI baseline.

Lato Regular and Bold are vendored from google/fonts revision d50d12f162efc7bde4ce60f64b03949c56c9f317, ofl/lato. See fonts/OFL.txt, STB-LICENSE.txt, native-fx/WDL-NOTICES.txt and native-tape/CLAP-LICENSE.txt.

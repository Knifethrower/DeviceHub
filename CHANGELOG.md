# Changelog

Versions follow [semantic versioning](https://semver.org/): a new feature raises the middle number, a fix the last
one. The version is `VERSION` in `devhubd.py` (the dashboard, the API and the log show it); each release is a git
tag `vX.Y.Z` on its commit. When you change DeviceHub: raise `VERSION`, add an entry here, tag the commit.

Releases before 1.8.0 were tagged afterwards, on the commit each one ended with; their code still says 1.0.

## 1.22.3 (2027-01-02)
- Live screen over SSH: the view often ended at once ("stream ended", or "stopped before its first frame"). The hub
  took a pipe read that returned part of a big packet for the end of the stream; it now waits for the whole packet.
  When a stream does end, the view shows why (the streamer's exit and the device's log).

## 1.22.2 (2027-01-02)
- Live screen over SSH (1.22.0) is a setting, **Live screen over SSH** (`live_over_ssh`), off by default: the streamers
  send UDP to the hub as before, and over SSH when it is on. Turn it on for a hub the devices can't reach, such as one
  in WSL; a UDP view that gets no frames says so. The streamers take both (`-` as the receiver: stdout).

## 1.22.1 (2027-01-02)
- Restarting the hub under WSL no longer cuts Windows off from it. While the port was closed for a moment,
  `wslrelay.exe` (which carries Windows' `127.0.0.1:8765` into WSL) broke: it kept taking connections from the
  dashboard and `devhub` but never passed them on, until WSL restarted. The service now gets its port from a systemd
  socket unit (`setup/devhub.socket.in`, installed by `setup/install.sh`), which holds it open while the hub
  restarts. A hub started by hand listens itself, as before. The port's backlog is 128 instead of 5.

## 1.22.0 (2027-01-02)
- Live screen comes over the device's SSH connection instead of UDP to the hub. A hub in WSL (NAT networking) gave
  the device its WSL address, which no handheld can reach: every live view failed with "sent no frames after 8 s".
  `dhcap` and `dhstream` now write their packets to stdout, each with its length in front, and quit when the
  connection closes, so a view that is closed or drops leaves no streamer running. Frame chunks are 16 KB instead
  of one MTU. The view says when the stream ends partway (**Restart** starts it again).
- `Other_src/build-streamers.sh` builds all four streamer binaries in throwaway Ubuntu containers (`dhstream` on
  20.04, so it still needs only glibc 2.27).

## 1.21.1 (2026-12-17)
- Installing from a URL with a query works: Discord's attachment links (`.../crosscode.zip?ex=...&is=...&hm=...&`)
  were refused for their `&`, and would have been named after the query. The URL goes to harbourmaster whole (quoted
  in the device's shell), and the port is named from the path (`crosscode.zip`) on the page and in the hub.

## 1.21.0 (2026-12-17)
- Files shows text files before editing them: double-click (or **View**) renders Markdown as a page (headings, lists
  and task lists, tables, code blocks, quotes, links, pictures; HTML in the file shows as text), and shows anything
  else with line numbers and syntax colours (shell, Python, Lua, C/JS, JSON, INI/`.gptk`, YAML, XML, diffs). A
  Markdown file's links to the device's other text files open in the viewer, and its pictures load from the device.
- The editor colours as you type (files up to 300 KB), opens at the top, and **Preview** shows your unsaved changes.
  **Wrap** wraps long lines in the viewer and the editor, and is remembered.
- Reading a picture from a device (`GET .../file`) says its type (`image/png`...), so the viewer can show it.

## 1.20.0 (2026-12-11)
- Files: dropping a folder on the list uploads it with everything in it (subfolders, empty ones too) instead of
  failing on the folder. A folder of the same name already there is merged into (asked first); the "an agent holds
  it" question is asked once per drop, not per file. The fs `mkdir` op takes `exist_ok`.

## 1.19.1 (2026-12-11)
- Screenshots are much faster: 0.4 s instead of 3.5-5 s on the TrimUI Smart Pro. Saving a shot's record checked
  every kept screenshot file one by one (345 of them, 2.5 s on `/mnt/c` under WSL) while holding the hub's lock,
  which also stalled every other request; one folder listing does it now. The capture route that worked on a device
  (kmsgrab, DRM read, `/dev/fb0`) is tried first for 10 minutes instead of trying the ones that always fail there,
  and the DRM and `/dev/fb0` reads are compressed on the device (3.7 MB to about 50 KB for a 1280x720 frame).

## 1.19.0 (2026-12-05)
- Devices stay awake between sessions' steps: DeviceHub keeps a device from dimming or sleeping for `awake_after_min`
  (30) minutes after its lock ends, and the whole time it is on the charger (`awake_plugged`, on), not only while it
  is locked. Sessions that release between steps, or release with a game still running, let the TrimUI Smart Pro
  fall asleep within 15 minutes. Both are in Settings. Out of service devices sleep as usual.

## 1.18.1 (2026-12-02)
- Waiting in line survives a busy hub. A queued `devhub acquire --wait` that got no answer to one poll (WSL under
  heavy load: up to the client's 60 s timeout) lost its place after 45 s, then took the unanswered call for a hub
  that had stopped, tried to start a second one (which only logged "local presets" and quit: it looked like the hub
  restarting) and gave up. Now the waiter keeps asking, the hub keeps its place for 3 minutes, and a waiter silent
  for 30 s no longer holds up a free device for the ones behind it. `devhub start` never starts a second hub while
  one holds the port. Calls that should be quick (locks, state) and took over 10 s are logged as "slow request".

## 1.18.0 (2026-11-28)
- FPS graphs (live and a session's) also draw CPU (all cores), the followed program's CPU (% of one core), memory
  used (% of total) and temperature on a second axis, with a checkbox per line to show or hide it (remembered in the
  browser). Sessions from before 1.17 have only FPS and show no checkboxes. A session's samples now include `apps`.

## 1.17.0 (2026-11-27)
- FPS readings and sessions include CPU and memory: the device's monitor (`dhfps-mon`) reads `/proc/stat`,
  `/proc/meminfo`, every process's CPU time and the CPU clock and temperature once a second, without starting
  programs (about 1% of one core more on a G350-class CPU). Each reading has `sys` (CPU of all cores, memory used
  and free, swap, MHz, °C) and `top` (the three busiest processes, CPU as % of one core and RSS); frame-counted
  programs get their own CPU and RSS. A session's summary, the FPS dialog, `devhub fps` and the CSV show them,
  including the averages and peaks of the program it follows. Older sessions are unchanged.
- `dhfps-mon-aarch64` rebuilt (with the folder and flatpak changes of 1.16.0); `Other_src/dhfps/build.sh`
  `ONLY=mon` builds just the two monitors.

## 1.16.0 (2026-11-19)
- x86_64 devices (Steam Deck, PCs, VMs): live screen, remote input and the FPS counter have x86_64 builds
  (`stream/dhcap-x86_64`, `helper/dhinput-x86_64`, `fps/dhfps-mon-x86_64`, `fps/libdhfps-x86_64.so`), picked by
  the device's `uname -m` (asked once per device). The build scripts in `Other_src/` make them with the host gcc;
  the preload library in a Debian bullseye container (glibc 2.31). Live screen and input still need root or
  password-free `sudo` on the device, as on ARM.
- Screenshots and the live-screen probe use the device's first `/dev/dri/card*`, not only `card0` (VMs and some
  boards number it `card1`).
- Live screen (dhcap): a blank `/dev/fb0` no longer wins over the real DRM plane just because its size matches the
  device profile's screen (a desktop or VM running at another resolution streamed a black console). Its log line
  shows the chosen source's size. The ARM builds of dhcap still need rebuilding with the cross compilers.
- The FPS tools on the device are now `libdhfps64.so` / `libdhfps32.so` (copied again once). On x86_64 they live
  in `~/.cache/devhub-fps` instead of `/tmp/devhub-fps`: RetroDECK and other flatpaks have their own `/tmp`, but
  share the home folder. The library and monitor find their folder from their own path (handhelds keep `/tmp`).
  There the PortMaster hook stays on across reboots until switched off. Switching the hook on rewrites its lines in
  `control.txt`, so a block pointing at another folder is replaced.
- FPS on x86_64: the counter also counts `glXSwapBuffers` (SDL on an X11 desktop draws with GLX, not EGL). A
  program in a flatpak has its own process numbers, so the monitor keeps its record while it has drawn in the last
  30 s instead of dropping it as a dead process. Only the x86_64 builds have these changes until the ARM ones are
  rebuilt.

## 1.15.4 (2026-11-18)
- The device card's *SSH* button (was *Copy SSH*) opens a shell on the device in a terminal: Windows Terminal under
  WSL, the desktop's terminal on Linux (found in the user's session, though the hub runs as a system service), or
  Settings > *Terminal command*. The window stays open when ssh fails, to show why. *Copy SSH command* moved to
  *More…*; server mode keeps only the copy.

## 1.15.3 (2026-11-18)
- Knulli (root, no `sudo`) with HTTP transfers on: copied and uploaded files no longer stay as `NAME.part`, and saving
  in the editor no longer says `sudo: command not found`. `sudo -n` is only tried by a non-root user on a device that
  has sudo; the final rename of a copy is checked (a failure is reported and the `.part` removed, instead of the job
  saying it worked); keeping a saved file's mode is best-effort (exFAT has none). A `.part` left by an earlier
  version passed its SHA-1 check: renaming it to drop `.part` gives the complete file.

## 1.15.2 (2026-11-18)
- DeviceHub flushes the device's card (`sync`) after a file copy, an install, a save in the file manager, and when a
  lock ends. Writes still in memory when a device crashes, is rebooted or loses power become lost clusters on exFAT
  and FAT cards: space marked used that no file holds, which only fsck/chkdsk gets back.

## 1.15.1 (2026-11-17)
- A big install over "Send files over HTTP" no longer fails on patchy Wi-Fi with "Requests error ... Read timed out".
  harbourmaster gives up after 10 s without data; the TrimUI Smart Pro paused up to 5.4 s while downloading 500 MB at
  1.4 MB/s, so a longer pause ended the download. When that happens, DeviceHub now sends the zip to the device itself
  (curl, which waits through pauses, else SSH; SHA-1 checked) and harbourmaster installs that copy.

## 1.15.0 (2026-11-13)
- `devhub pad DEV BUTTON...` presses buttons on the device's virtual gamepad, so an agent can work a GUI and check it
  with `devhub shot`: chords (`select+y`), repeats (`down*3`), waits (`2s`), `--hold`/`--gap`; `start`, `stop` and
  `status` plug it in, unplug it and say whether it is. AGENTS.md has a "Driving the screen" section and API.md the
  input calls and event format.
- `devhub install` (and the page's Install) takes PortMaster themes: a zip with a `theme.json` at the top or in one
  folder. It's named `<name>.theme.zip` on the device, which is how harbourmaster knows a theme, and goes to PortMaster's
  themes folder; no game list refresh. The check says what's wrong with one PortMaster can't load (a theme.json that
  doesn't parse, two of them, files that would overwrite each other).
- Releasing a device unplugs the virtual gamepad and keyboard, so the next holder starts without them.
- The page's d-pad sent the wrong axes (6 and 7, throttle and rudder, with up/down and left/right swapped): its
  on-screen d-pad and a gamepad's d-pad passed through the page now send the hat (16 and 17).

## 1.14.1 (2026-11-11)
- Brings in 1.13.1 (the device editor shows why a save failed), which was made alongside 1.14.0.

## 1.14.0 (2026-11-11)
- Server mode can use the sign-in in front of it (forward auth: Authelia, Authentik, oauth2-proxy) instead of its own
  password: signed-in members of `DEVHUB_SSO_GROUP` (`admins`) get the page with no DeviceHub login, and **Log out**
  shows who and goes to `DEVHUB_SSO_LOGOUT`. The person's headers count only beside a secret the proxy adds
  (`DEVHUB_SSO_SECRET`, at least 16 characters); `DEVHUB_SSO_IGNORE_USERS` are never people. With `DEVHUB_SSO_URL`,
  the port serves only devices and agents, and browser pages there go to the signed-in address. Header names can be
  changed (Authentik's, say). `DEVHUB_PASSWORD` is optional behind a sign-in. The log says whether the sign-in is on and,
  once each, why it isn't working. The compose file loads `sso.env`. See docs/SSO.md.
- A request made by another site's page (`Sec-Fetch-Site` same-site or cross-site) can no longer act as the user with
  the page's login: another name under the same domain could otherwise POST with the cookie.

## 1.13.1 (2026-11-10)
- The device editor says why a save failed, in a red line above Save, and highlights the field it is about
  (duplicate id, missing IP address, bad user name, no CFW picked, ...). Messages used to appear behind the open
  window, so a refused save looked like nothing happened. Messages now show above every open window.

## 1.13.0 (2026-11-09)
- Hold limit: an agent that has held a device for 60 minutes (setting, 0 = off) can't extend its lease while others
  wait, so one long session can't starve the line. It keeps the lock until it releases; a running `--watch` job and
  locks taken in the web UI are exempt.
- `acquire --watch NAME --release-on-exit`: the lock is released as soon as the job ends and the device is clean,
  instead of asking the holder. Ideas from issue #7.

## 1.12.0 (2026-11-08)
- Add card profile starts empty and asks for the card's CFW. Login, folders, front-end commands and the name then come
  from that CFW alone, instead of a guessed CFW with leftovers from an earlier pick. Saving needs a CFW on every profile.

## 1.11.3 (2026-11-08)
- Card profiles: when a device first gets profiles, only one with the CFW the device already had inherits its saved
  host key and password. The first row used to inherit them whatever it was, so a profile for a new card was refused
  with a host key mismatch and could never learn its key. The mismatch message now names the way out.

## 1.11.2 (2026-11-08)
- A device that is on the network but refuses SSH shows as "on network, SSH off" instead of "offline".

## 1.11.1 (2026-11-08)
- A `devhub` command that finds the hub down no longer starts a loose copy when DeviceHub is installed as a systemd
  service: it waits for a restarting service, else starts the service. A loose copy took the port and kept the
  service from coming back.

## 1.11.0 (2026-11-07)
- Locked devices stay awake: while a lock is held (or its holder is being asked whether it still needs the device),
  muOS doesn't dim the screen or sleep (a process from its idle watch list) and Knulli's battery-saver is paused (a
  pause file). It ends when the lock does, or by itself 10 minutes after DeviceHub stops renewing it.

## 1.10.0 (2026-11-03)
- Files: a file manager on each device card. Browse folders, upload (also by dropping files), download, edit text
  files, new folder/file, rename, permissions, copy/cut and paste, delete. Listing needs no lock; changes ask you first
  when an agent holds the device, and sessions need the lock (`GET`/`POST /api/devices/<dev>/fs`, see docs/API.md).
- `PUT /api/devices/<dev>/file` (`devhub push`) keeps the permissions of a file it replaces: an edited or re-pushed
  launcher stays executable. On a non-root device (dArkOS) it uses `sudo -n` when the folder or the file isn't the
  user's (a port PortMaster installed as root), keeping the file's owner; `GET` (`devhub pull`, Edit, Download) reads
  a file the user can't with `sudo -n` too.
- tests/files_smoke.sh: the file manager API against the fake device.

## 1.9.0 (2026-11-02)
- Server image: starts again (numpy is optional, with plain-Python fallbacks; the image installs numpy and Pillow),
  and ships the device tools (fps/, stream/, helper/, inject_script2.txt): FPS, live view and remote input work.
- Live view: works without `ip` (the server image); a start that fails says why instead of "internal error".
- Live view on every device: without a Wayland compositor it's `dhcap` (static, aarch64 and armhf: no libraries on the
  device), which picks the DRM plane or /dev/fb0 that shows the screen like screenshots do (GPU-drawn buffers through
  their dma-buf), follows a switch, and sends RGB565 only when the picture changed. dhstream's DRM route failed on
  AmberELEC, Knulli, spruce and dArkOS (no libwayland, an empty plane, GPU buffers), and leaked a GEM handle per
  frame. A start that sends nothing shows the device's streamer log.
- `devhub push` to a non-root user (dArkOS) left a root-owned file when the folder above was read-only (/tmp).
- Remote input on a non-root device (dArkOS): the helper runs with sudo (/dev/uinput is root's), and it and the live
  view streamer are uploaded as the user's own files (written as root they stayed non-executable: input never
  started); stopping a stale helper no longer matches its own shell.
- Live view: stopping it on a non-root device (dArkOS) left the streamer running (it runs with sudo), still sending to a
  port the next live view would get; the receiver takes one sender: its device's address, or (NAT, adb forwarding) the only other one after 1.5 s.
- Beacon autostart is per device and off by default: switched on the beacon list (per device, or All on/off) and
  sent in the signed answer; on, it only starts on the network it was switched on in. A running beacon stops when
  the device joins another network. SSH off: the beacon starts it for this boot the way the CFW's menu does.
- Beacon in a Flatpak (RetroDECK on a Steam Deck): finds its address without `ip`/`ifconfig` (/proc/net/fib_trie), reports
  PortMaster's folders as the host sees them (/var/data is ~/.var/app/<app>/data), has no autostart, and stops when the
  app quits (left running it kept the sandbox, and Steam's "game running", alive).
- muOS: a front-end stop no longer leaves the menu running (another copy per stop/start). Devices added earlier
  get fixed preset fields at start (`PRESET_OLD`). New spruce preset.
- Installs: harbourmaster gets `<name>.md5?md5=<hex>` (the .md5 file is served too), so every PortMaster version
  checks the download.
- Proxied wiki/website pages run sandboxed (their own origin) and only the hub's page may frame them; the page
  takes download messages only from that frame. The wiki's download catching works (its regexes were escaped twice).
- Remote input needs the lock for agents; `devhub fps` reports why the monitor didn't start, and exits 1 with no
  readings.
- Logs: `DEVHUB_LOG_STDERR=1` (set in the image) also writes the log to stderr; a dropped browser connection no
  longer prints a traceback.
- Tests: the smoke tests use free ports and never the caller's hub.

## 1.8.0 (2026-10-31)
- Console: *Save* downloads the whole log file from the device (a port's log from Installed ports, or any followed
  file).
- Version numbers and this changelog.

## 1.7.0 (2026-10-31)
- FPS: live frame rate per device (card button, `devhub fps`) from screen flips (any program, no setup) and inside
  programs (LD_PRELOAD counter, optionally for every port launched from PortMaster); tracked sessions with average,
  1% low, minimum, worst frame, graph and CSV.
- Knulli's Bluetooth agent no longer counts as a running app.

## 1.6.2 (2026-10-31)
- Installs: harbourmaster's exit code is read even when its last line has no newline (a finished install was
  reported as failed).

## 1.6.1 (2026-10-31)
- Installs: harbourmaster's temporary folder is on the SD card, not in `/tmp` (RAM), so big zips fit.
- Installs: a crash harbourmaster catches (and still exits 0 after) is reported as a failure.

## 1.6.0 (2026-10-31)
- Port installs with *Send files over HTTP* on: harbourmaster downloads the zip itself (md5 checked).
- `devhub push` refuses port zips, `PortMaster.zip` and runtimes (use `devhub install`; `--force` to copy anyway).

## 1.5.0 (2026-10-31)
- *Send files over HTTP* covers every file sent to a device (installs, runtimes, `devhub push`, remote agents'
  pushes), with an SSH fallback; under WSL a Windows-side server (`winserve.py`) makes it reachable.

## 1.4.0 (2026-10-31, pull request #3 by Dia2809)
- Live screen streaming, remote input, and a PortMaster catalog and wiki browser.

## 1.3.1 (2026-10-30)
- Shut down works on dArkOS (sudo there keeps the user's PATH, which has no `/sbin`); a failed shutdown is
  reported.

## 1.3.0 (2026-10-30)
- Your own CFW presets in `data/presets.json`, with extra Console log sources.

## 1.2.0 (2026-10-29, pull request #2 by kloptops)
- Remote agents: per-agent tokens; `devhub run`, `push` and `pull` through the hub.
- muOS preset: loads `func.sh`, where `FRONTEND` is defined.

## 1.1.0 (2026-10-29, pull request #1 by kloptops)
- Server mode: one hub on a LAN server; handhelds announce themselves with the DeviceHub Beacon port.
- Install on all: devices fetch the zip from DeviceHub over HTTP; `PortMaster.zip` installs as a PortMaster update.
- muOS preset: front end stop/start with `FRONTEND`; `frontend.sh` is the front-end process.

## 1.0.1 (2026-10-28)
- The laptop preset is no longer part of the public code.

## 1.0.0 (2026-10-28)
- First public release: device locks with approval, queues, shared SSH connections, dashboard, installs through
  PortMaster, screenshots, Console, Claude Code hooks and an agent guide. Linux and Windows (WSL); 0BSD.

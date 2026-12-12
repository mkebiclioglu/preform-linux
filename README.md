# PreFormServer on Linux

Run the Windows build of [Formlabs PreFormServer](https://formlabs.com/support/Formlabs-API-downloads-and-release-notes) under Wine. A Linux server or CI runner can prepare models, estimate print times and save `.form` files through the Local API. Xvfb provides the display and software rendering handles graphics, so the host needs no GPU.

**Start with Docker** on an x86-64 Linux host. For a user-level service, follow the [Ubuntu instructions](#install-directly-on-ubuntu). Printers work by IP or through a Formlabs account. Automatic LAN discovery and USB connections are unavailable under Wine.

## Run a first job with Docker

Install Git, Docker with Compose, curl and Python 3. From a terminal, start the service with your user and group IDs so you can read the output files.

```bash
git clone https://github.com/mkebiclioglu/preform-linux.git
cd preform-linux
mkdir -p jobs
PUID=$(id -u) PGID=$(id -g) docker compose up
```

The first start downloads PreFormServer from Formlabs, verifies its signature and caches it in the `preform-data` volume. The public image contains no Formlabs software. If you can’t pull the image, run `docker compose up --build` with the same user and group settings.

Wait for `PreFormServer is ready`. In a second terminal in the repository root, run the [smoke test](examples/smoke.sh).

```bash
curl -fsS http://127.0.0.1:44388/
bash examples/smoke.sh
```

The first command returns version information. The script generates a 10 mm cube, prepares it, estimates print time, saves `jobs/cube.form` and tests the built-in virtual Form 4. It replaces any existing `cube.stl`, `cube.form` and `cube.png` in the jobs directory. Look for `[PASS]` lines and a nonempty `cube.form`.

Stop the service with `docker compose down`. The named volume keeps the installation for the next start.

## Pass files to the API

The same file has three paths. Use the Wine path in API requests.

| Where | Example |
| --- | --- |
| Host, relative to this repository | `./jobs/bracket.stl` |
| Docker container | `/jobs/bracket.stl` |
| PreFormServer | `Z:/jobs/bracket.stl` |

Save to `Z:/jobs/bracket.form` to get `./jobs/bracket.form` on the host. If the API can’t open a model, check the bind mount and ownership first. For a chat client, see [MCP configuration](#using-it-from-formlabs-local-mcp).

> PreFormServer has no authentication. Keep the [Compose port](docker-compose.yml) bound to `127.0.0.1`. A direct installation listens on all interfaces, so restrict access before starting it.

## Install directly on Ubuntu

Needs Wine **11.5 or newer**, Xvfb, curl, unzip and osslsigncode. Distro Wine
will not do: PreFormServer 3.63's Qt imports the Windows ICU libraries, which
Wine only gained in 11.5 (March 2026), and Ubuntu 24.04 ships 9.0. Install
[WineHQ devel](https://wiki.winehq.org/Ubuntu) (11.13 or newer runs it as is;
11.5 to 11.12 also need `gcc-mingw-w64-x86-64` so the installer can build a
tiny `dnsapi.dll` shim).

```bash
# Ubuntu 24.04: WineHQ devel + the rest
sudo dpkg --add-architecture i386
sudo mkdir -pm755 /etc/apt/keyrings
sudo curl -fsSL https://dl.winehq.org/wine-builds/winehq.key -o /etc/apt/keyrings/winehq-archive.key
sudo curl -fsSL https://dl.winehq.org/wine-builds/ubuntu/dists/noble/winehq-noble.sources -o /etc/apt/sources.list.d/winehq-noble.sources
sudo apt update && sudo apt install --install-recommends winehq-devel
sudo apt install xvfb osslsigncode curl unzip

git clone https://github.com/mkebiclioglu/preform-linux.git ~/preform-linux
~/preform-linux/bin/preform-linux install    # download, verify, install, init the Wine prefix
~/preform-linux/bin/preform-linux run        # foreground; Ctrl-C stops it
```

`~/preform-linux/bin/preform-linux doctor` explains what is missing. `systemd/preform-server.service`
is a user unit that keeps it running. Paths given to the API are Wine paths:
`/home/me/parts/x.stl` is `Z:/home/me/parts/x.stl`.

## Printers

| Connection | How to use it |
| --- | --- |
| Built-in virtual printer | Choose `Form 4` with `connection_type: VIRTUAL` to generate a job locally. This is the default smoke test. |
| [Network simulator](sim/README.md) | Use `PREFORM_PRINTERS=172.28.0.35 docker compose --profile sim up` to exercise discovery and file transfer without a physical printer. |
| Physical printer | Assign a stable IP and set `PREFORM_PRINTERS=10.0.0.21,10.0.0.22` before `docker compose up`. Substitute your printer addresses. |
| Formlabs account | Configure the account variables below to use Dashboard printers and Fleet Control. Account login is outside CI coverage. |

The service probes configured addresses at startup and every ten minutes. To check one manually, run `docker compose exec preform preform-linux printers 10.0.0.21`. Look for the device in `GET /devices/` before using its name or IP in a print request.

**SLS limits vary by release.** On PreFormServer 3.63, Fuse X1 preparation works with `FUSX-1-0`, material `FLP12G01` and a 0.11 mm layer height. That release omits the family from `list-materials` and rejects automatic packing, layout and virtual or simulated SLS uploads. Version 3.65.1 includes Fuse X1 in the material list. See the [simulator notes](sim/README.md) for tested device behavior.

## Using it from formlabs-local-mcp

[formlabs-local-mcp](https://github.com/mkebiclioglu/formlabs-local-mcp) 1.0.6
and newer talk to a Wine-hosted PreFormServer directly, mapping file paths for
you. For Docker, replace `/home/me/preform-linux/jobs` below with the absolute path of your own jobs directory.

```
PREFORM_SERVER_URL=http://127.0.0.1:44388
PREFORM_SERVER_PATH_STYLE=wine
PREFORM_PATH_MAP=/home/me/preform-linux/jobs=Z:/jobs
```

For a bare-metal install only the first two lines are needed (a Linux path
`/home/me/x.stl` becomes `Z:/home/me/x.stl`). Every MCP tool then works as on
macOS: `import_model`, `auto_support`, `save_form`, `discover_devices` with an
`ip_address`, `print_to_printer` with an IP or, after `login`, a Fleet Control
queue.

## How it works

- **Wine, headless.** PreFormServer is a Qt 6 application that needs a display
  even without a window, so `run` starts a private Xvfb. Rendering goes through
  the Mesa software renderer that Formlabs bundles (`opengl32sw.dll`) via
  `QT_OPENGL=software`; no GPU or GLX is required.
- **Wine 11.5+.** Qt6Core in PreFormServer 3.63 imports `icuuc.dll`, the ICU
  build Windows 10 ships in System32. Wine added `icu`, `icuuc` and `icuin`
  in 11.5; on anything older the loader stops with `STATUS_DLL_NOT_FOUND`
  before a single line of PreFormServer runs. `install` and `run` refuse older
  Wine with a clear message (`PREFORM_WINE_UNCHECKED=1` overrides, for older
  PreFormServer releases whose Qt did not use ICU).
- **The dnsapi problem.** Right after opening its HTTP port PreFormServer calls
  `DnsStartMulticastQuery` (Windows mDNS) to look for printers. Wine aborts a
  process on the first call to a function it does not export, and no Wine
  release before 11.13 exported this one, so PreFormServer died at
  "starting HTTP server". Wine 11.13 (July 2026, commits `c13fd5de90` and
  `11bca8ddea`) added it as a stub that reports success. For older Wine,
  `shim/dnsapi.c` is a small DLL that does the same (plus the handful of
  dnsapi entry points Qt and Wine's own iphlpapi, ws2_32 and netapi32 expect)
  and is loaded with `WINEDLLOVERRIDES=dnsapi=n,b`; the installer builds it only
  when needed.
- **After "READY FOR INPUT".** `run` watches PreFormServer's output; once it is
  ready it logs in to Formlabs if an account is configured and probes the
  configured printers, then keeps re-probing on the interval. Passwords are
  sent to the loopback API from a pipe, never on a command line.
- **No debugger hangs.** The Wine prefix disables `winedbg` auto-attach
  (`AeDebug\Auto = 0`), so a crash exits instead of parking the process for a
  debugger that never comes. A server that never reports ready within
  `PREFORM_STARTUP_TIMEOUT` is stopped so a supervisor can restart it.
- **Clean shutdown.** `run` traps SIGTERM/SIGINT, stops PreFormServer, kills the
  wineserver and its Xvfb. The container uses `tini` as PID 1.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `PREFORM_LINUX_HOME` | `~/.local/share/preform-linux` (`/data` in Docker) | Install root: PreFormServer, Wine prefix, metadata. |
| `PREFORM_PORT` | `44388` | Port PreFormServer listens on. It binds all interfaces and has no authentication. |
| `PREFORM_VERSION` | `latest` | Pin a PreFormServer release, e.g. `3.63.0`. |
| `PREFORM_PRINTERS` | unset | Printer IPs or hostnames, comma or space separated, probed once the server is up. |
| `PREFORM_PRINTERS_TIMEOUT` | `10` | Seconds to wait for each probed printer. |
| `PREFORM_PRINTERS_INTERVAL` | `600` | Seconds between re-probes; `0` probes once. |
| `FORMLABS_USERNAME`, `FORMLABS_PASSWORD` | unset | Formlabs account; the server logs in once it is up. |
| `FORMLABS_ACCESS_TOKEN` | unset | Token alternative to username/password. |
| `FORMLABS_PASSWORD_FILE`, `FORMLABS_ACCESS_TOKEN_FILE` | unset | Read the secret from a file (Docker secrets). |
| `PREFORM_TELEMETRY` | `0` | `1` lets PreFormServer send telemetry. |
| `PREFORM_INSTALL_UNVERIFIED` | `0` | `1` accepts a download whose signature cannot be checked (osslsigncode missing). |
| `PREFORM_SHIM` | auto | `1` always installs the dnsapi shim, `0` never. Auto: only when Wine < 11.13. |
| `PREFORM_SHIM_DLL` | unset | Prebuilt shim to use instead of compiling (the Docker image sets this). |
| `PREFORM_SHIM_TRACE` | `0` | `1` logs the mDNS queries PreFormServer makes (needs the shim). |
| `PREFORM_WINE_UNCHECKED` | `0` | `1` skips the Wine >= 11.5 check. |
| `PREFORM_STARTUP_TIMEOUT` | `300` | Seconds to wait for `READY FOR INPUT`; PreFormServer is stopped if it never gets there. `0` disables. |
| `PREFORM_XVFB` | auto | `1` always starts Xvfb; `0` uses `$DISPLAY`. Auto: Xvfb when no DISPLAY. |
| `QT_OPENGL` | `software` | Qt renderer. `desktop` uses Wine's OpenGL (needs GLX). |
| `WINEPREFIX`, `WINEDEBUG`, `WINEDLLOVERRIDES` | prefix under home, `-all`, `mscoree=d;mshtml=d` | Passed to Wine. |

Docker build arguments: `WINE_BRANCH` (`devel`), `WINE_VERSION`
(`12.0~rc1~noble-1`), `PREFORM_VERSION` (`latest`), `BUNDLE` (`0`). Container
environment: `PUID`/`PGID` (`1000`) own `/data` and `/jobs`; every `PREFORM_*`,
`FORMLABS_*`, `QT_*` and `WINE*` variable is passed through to PreFormServer.
Image tags: `latest` and `X.Y.Z` from releases, `main` from every green build of
the main branch.

## Running it in production

- One container (or unit) per PreFormServer; it is single-tenant and keeps
  scene state in memory. Scale by running more of them on different ports.
- Put a reverse proxy with authentication in front of the port if anything but
  localhost must reach it; the API has none of its own.
- Mount the directory your pipeline writes models to at `/jobs` and speak `Z:/jobs/...`
  to the API. Output `.form` files land in the same place.
- Pin `PREFORM_VERSION` and the image tag; the weekly CI run here tells you
  when a new PreFormServer or Wine release breaks something before you upgrade,
  and a daily workflow opens a pull request, tested on the new release, when
  Formlabs ships one.
- The health check (`GET /` answering) turns healthy about a minute after
  start, later on the very first start while PreFormServer downloads.

## Security

- Downloads only from `https://downloads.formlabs.com/PreFormServer/Release/…`,
  with the zip scanned for path traversal before extraction, and
  `PreFormServer.exe` verified with `osslsigncode` against the pinned Microsoft
  Identity Verification root (`certs/`) requiring a Formlabs Inc. leaf. A failed
  check leaves the previous install untouched.
- PreFormServer is an unauthenticated HTTP server that reads and writes files
  as the user running it. Publish the port on loopback only
  (`127.0.0.1:44388:44388`, as `docker-compose.yml` does) or firewall it. In the
  container it runs as an unprivileged user and only `/data` and `/jobs` are
  writable and persistent.
- Account credentials are read from the environment or a secrets file, sent to
  the loopback API through a pipe, and never logged.
- Telemetry is off unless you turn it on.

## Licensing

This repository is MIT. It ships no Formlabs code: PreFormServer is fetched from
Formlabs at install time and is covered by the
[Formlabs API License Agreement](https://formlabs.com/legal/formlabs-api-license-agreement/)
and the PreForm terms; running it under Wine is your call under those terms. Keep any image built with `BUNDLE=1` private. Not affiliated with or endorsed by
Formlabs Inc.

## Development

```bash
shellcheck -S warning -x bin/preform-linux docker/*.sh examples/smoke.sh
make -C shim check                  # needs gcc-mingw-w64-x86-64
docker build -f docker/Dockerfile -t preform-linux:dev .
```

CI (`.github/workflows/ci.yml`) lints, builds the shim, builds the image with
WineHQ devel and runs `examples/smoke.sh` against it (including discovery of and
a print to the simulated printer, a print to the virtual Form 4, and the
`printers` subcommand), repeats the smoke test on a bare Ubuntu 24.04
runner with WineHQ devel and the dnsapi shim forced on with tracing, and
publishes the image to GHCR after the checks pass. The weekly run checks for regressions in PreFormServer and Wine.
See `CHANGELOG.md` for what changed.

## Roadmap

- Real mDNS in the shim (or upstream in Wine) for zero-config LAN discovery.
- A winelib `libusb-1.0.dll` bridge for USB printers, if anyone needs one.
- arm64 hosts (Raspberry Pi, Apple Silicon without Rosetta) via FEX/box64:
  unexplored.

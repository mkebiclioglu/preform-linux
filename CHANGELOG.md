# Changelog

## Unreleased

- A crashed PreFormServer now exits instead of hanging: the registry command that turns off
  winedbg's auto-attach used doubled backslashes and never took effect.
- `run`: when PreFormServer exits by itself, Xvfb and the Wine server are cleaned up and
  the exit status is PreFormServer's (it was always 1, with Xvfb left running).
- `install`: an installed server starts without reaching formlabs.com. A pinned
  `PREFORM_VERSION` that is already installed is not looked up, and with `latest` an
  unreachable downloads page keeps the installed copy. Containers no longer restart-loop
  offline.
- Signature check: `PREFORM_INSTALL_UNVERIFIED=1` only covers a missing osslsigncode; a
  signature that was checked and failed is always refused. The signer's subject is split
  into its fields before comparing, so text inside another field cannot pass as
  `CN=Formlabs Inc.`.
- Errors that used to end the script without a message now say what is wrong: Wine or
  xvfb-run missing, no release on the downloads page, `doctor` offline.
- Docker: `PUID=0` (rootless Podman) no longer loops in the entrypoint. Compose passes
  `FORMLABS_ACCESS_TOKEN` and `PREFORM_PRINTERS_INTERVAL` through.
- `examples/smoke.sh` fails a step whose request was refused, and a print without a job id.
- The update check reads API versions written like `1.0.0-alpha.2`.
- Checked against PreFormServer 3.66.0 (Local API 1.0.0-alpha.2). Nothing changes in how it
  is installed or run under Wine. Its support endpoints now take PreForm's support fields
  (a breaking change), so clients that send support settings may need updating.

## 0.3.6 (2026-12-08)

- Docker image: Wine 12.0-rc1 (was 11.23), rebuilt on current Ubuntu 24.04 packages.
- CI: actions/setup-node 7.2.0.
- Checked against PreFormServer 3.65.2 (Local API 1.0.5). Formlabs' notes list only the
  update to PreForm 3.65.2; nothing changes for Linux users.

## 0.3.5 (2026-12-02)

- Docker image: Wine 11.23 (was 11.22), rebuilt on current Ubuntu 24.04 packages.
- Checked against PreFormServer 3.65.1.

## 0.3.4 (2026-11-27)

- Checked against PreFormServer 3.65.1 (Local API 1.0.4): the CI runs, which install the
  latest release, pass on the Docker image and on bare metal. 3.65.1 lists the Fuse X1 in
  `list-materials`.

- Signature check: only the certificate under osslsigncode's "Signer's certificate:" heading
  is accepted as the signer. osslsigncode up to 2.7 (Debian 12 ships 2.5) also prints
  every certificate embedded in the signature, and a "Formlabs Inc." subject found there
  used to satisfy the check. The image's osslsigncode 2.8 does not print that list.
- Downloads refuse a redirect to anything but HTTPS.
- Docker image: Wine 11.22 (was 11.20).
- CI: docker/login-action 4.8.0.

## 0.3.3 (2026-10-23)

- Docker image: Wine 11.20 (was 11.19), rebuilt on current Ubuntu 24.04 packages.
- Checked against PreFormServer 3.64.1: the CI runs, which install the latest release,
  pass on the Docker image and on bare metal.
- CI: actions/upload-artifact 7.0.2; Dependabot waits 3 days before proposing new releases.

## 0.3.2 (2026-10-03)

- Docker image: Wine 11.19 (was 11.18). Still PreFormServer 3.63.1 (Local API 0.9.31).
- dnsapi shim: the override is now `dnsapi=n,b`, so Wine's own services fall back to the
  builtin dnsapi. With `n` alone, Wine 11.19's service manager failed to start and
  PreFormServer never came up on bare metal with the shim installed.

## 0.3.1 (2026-09-27)

- Checked against PreFormServer 3.63.1 (Local API 0.9.31): the CI runs, which install
  the latest release, pass on the Docker image and on bare metal. Fuse X1 behaves as in
  3.63.0.
- Docker image: Wine 11.18 (was 11.17).
- Simulator: `--capabilities`, list-shaped compatibility, build number and printer
  state options, and SLS identities that report the capability names PreFormServer's
  print settings ask for. `research/README.md` records why a simulated SLS printer
  still cannot take a job: PreFormServer derives SLS capabilities from genuine
  firmware versions, not from anything the printer reports.
- CI: GitHub Actions pinned to commit SHAs (checkout 7, upload-artifact 7, Docker
  actions on Node 24) and kept current by Dependabot.

## 0.3.0 (2026-09-18)

- **Simulated printer.** `sim/printer-sim.py` is a fake Formlabs printer on TCP port
  35 that PreFormServer discovers by IP, lists as a connected Form 4 / Fuse 1+ /
  Fuse X1 with tank and cartridge, and prints to: calibration, job metadata, the
  job file and every layer arrive at the simulator. `docker compose --profile sim
  up` runs it as the `printer-sim` sidecar. The CI discovers it and prints to it on
  every run, on the Docker image and on bare metal.
- The reply schemas were read from PreFormServer's binary (`research/README.md`):
  envelope `Id/ReplyToMethod/Version/Success/Parameters/Error`, `GetInformation_v1`,
  the `GetStatus` family, and the print sequence `GET_CALIBRATION`, `START_JOB`,
  `UPLOAD_FILE`, `UPLOAD_LAYER`.
- **Fuse X1.** Documented what PreFormServer 3.63.0 can do for it (job prep with
  `FUSX-1-0` / `FLP12G01` / 0.11 mm, estimate, `.form`, network print) and what it
  cannot (not in `list-materials`, no other settings, no 3D packing, virtual
  printer refuses jobs). `examples/smoke.sh` prints to the simulator when
  `SMOKE_SIM_PRINTER` names it.

## 0.2.1 (2026-09-18)

- The repository and the GHCR image are public.
- The smoke test (and so CI) sends the prepared job to PreFormServer's built-in
  virtual Form 4 and checks for a `job_id`: the print path is exercised on every run.
- CI probes 198.51.100.1 instead of 192.0.2.1: PreFormServer parks its virtual
  printers on 192.0.2.x, so the old address was a virtual Form 3B.
- `research/`: what a directed printer probe looks like on the wire (TCP port 35,
  length-prefixed JSON, `PROTOCOL_METHOD_GET_INFORMATION`), the protocol vocabulary
  from the binary, a fake printer to experiment with, and the workflow that runs it.
  Verified that the probe goes out under Wine with and without the shim.
- README: printers by IP, virtual printers as a dry run, Fuse X1 status.

## 0.2.0 (2026-09-18)

Automation-ready release.

- **Printers by address.** `PREFORM_PRINTERS=10.0.0.21,10.0.0.22` makes the server
  probe those printers as soon as it is up (the Local API's directed
  `discover-devices`, no mDNS involved) and again every `PREFORM_PRINTERS_INTERVAL`
  seconds, so `GET /devices/` and the MCP's `list_devices` stay populated.
  `preform-linux printers [ip ...]` does the same on demand and prints the device list.
- **Formlabs account.** `FORMLABS_USERNAME`/`FORMLABS_PASSWORD` or
  `FORMLABS_ACCESS_TOKEN` (or `*_FILE` variants for Docker secrets) log the server in
  once it is ready, which unlocks Fleet Control queues and Dashboard printers.
  `preform-linux login` does it on demand.
- **Prebuilt image** on GHCR: `ghcr.io/mkebiclioglu/preform-linux` (`:latest`,
  `:0.2.0`, `:main`). It still contains no Formlabs software.
- **Shim tracing.** `PREFORM_SHIM_TRACE=1` logs the mDNS queries PreFormServer
  makes, the groundwork for a real mDNS implementation.
- Container: every `PREFORM_*`, `FORMLABS_*`, `QT_*` and `WINE*` variable now
  crosses the privilege drop; `libgnutls30t64` added for Wine's TLS (account login).
- `doctor` reports printers, account and, when the server is up, known devices.
- The smoke test now exercises broadcast and directed discovery.

## 0.1.0 (2026-09-17)

First working version: PreFormServer 3.63.0 under Wine 11.17, headless, in Docker
and on bare metal, with the dnsapi shim for Wine 11.5 to 11.12.

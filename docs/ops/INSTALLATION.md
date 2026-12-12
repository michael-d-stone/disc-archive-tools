# Installation

Debian 12 is the documented build platform. The operations audit used Debian 12
on x86-64. See the [dependency inventory](../DEPENDENCIES.md) for tested versions.
Treat another distribution, release, architecture, or library version as a new
environment and run the [maintenance checks](MAINTENANCE.md#regression-checks).
Start with a complete checkout at the revision you intend to install, including
`vendor/`. Keep that revision and the dependency versions with your build record.

## Prepare the system

Run these commands on Debian 12. Add `libbluray-bin` for the optional
`bd_list_titles` command and `rsync` for the restore procedure.

```bash
sudo apt update
sudo apt install git build-essential pkg-config nasm xz-utils gnupg \
  libdvdread-dev libdvdnav-dev libbluray-dev libudfread-dev lsdvd python3
sudo apt install libbluray-bin rsync
```

Bash, GNU coreutils, GNU tar, and the standard Debian runtime are expected.
The runtime needs Python 3, Bash, `lsdvd`, the installed helpers and their
shared libraries, and the specialized `ffmpeg` and `ffprobe`. The development
packages pull in the corresponding shared libraries. Build as an ordinary user.
Use elevated permissions for the default system installation only. Run archive
jobs as the user who owns the output and can read the source.

To recreate a checkout, use a saved Git repository or bundle and the commit
from the build record. Skip this step if you already have that checkout.

```bash
repository="/path/to/saved/disc-archive-tools.bundle"
revision="recorded-commit-id"
git clone "$repository" disc-archive-tools
git -C disc-archive-tools switch --detach "$revision"
cd disc-archive-tools
```

## Authenticate the vendored FFmpeg source

From the checkout root, run the following in Bash. Compare the expected
fingerprint with your trusted record of the upstream release key. The project's
record of that check is in [vendor/README.md](../../vendor/README.md). The
checksum list checks the three vendored files against the checkout. The
signature check authenticates the tarball using the pinned key. Stop if either
check fails and recover the files from a trusted copy of the project revision.

```bash
(
  set -eu
  cd vendor
  sha256sum -c SHA256SUMS
  key_home=$(mktemp -d)
  trap 'rm -rf -- "$key_home"' EXIT
  expected=FCF986EA15E6E293A5644F10B4322F04D67658D8
  gpg --homedir "$key_home" --batch --output "$key_home/release.gpg" \
    --dearmor ffmpeg-devel.asc
  gpgv --homedir "$key_home" --keyring "$key_home/release.gpg" --status-fd 1 \
    ffmpeg-9.0.1.tar.xz.asc ffmpeg-9.0.1.tar.xz > "$key_home/status"
  grep -F "[GNUPG:] VALIDSIG $expected " "$key_home/status"
)
```

## Build and install

From the checkout root, build both components first, then install them.

```bash
make ffmpeg
make disc-archive-tools
sudo make install-ffmpeg
sudo make install-disc-archive-tools
```

| Component | Default | How it is selected |
| --- | --- | --- |
| FFmpeg source | `vendor/ffmpeg-9.0.1.tar.xz` | The Makefile derives the archive name from `FFMPEG_VERSION`. Keep the archive, extracted top-level directory, and checksum list in sync. |
| FFmpeg build tree | `build/ffmpeg-9.0.1/` | `make ffmpeg` rechecks `vendor/SHA256SUMS`, deletes its configured build directory, and extracts the tarball again. Use the default or a separate checkout. Changing `FFMPEG_BUILD` alone leaves the tar extraction destination unchanged. |
| FFmpeg install | `/opt/ffmpeg-dvd/` | `FFMPEG_PREFIX` is passed to `configure` when building. `install-ffmpeg` uses the generated configuration. Archive scripts look for both binaries under `/opt/ffmpeg-dvd/bin` by absolute path. |
| Archive utility install | `/usr/local/bin/` | `PREFIX` defaults to `/usr/local` and `BINDIR` to `$(PREFIX)/bin`. Put the chosen `BINDIR` on `PATH` and keep the scripts and shared implementations together. |
| Staged install | Temporary root | Pass an absolute `DESTDIR` on installation to prepend a staging root to the final paths. This leaves the configured runtime paths in place. |

If you override `FFMPEG_ARCHIVE`, authenticate the actual input tarball as
well. The Makefile's checksum step checks the entries in `vendor/SHA256SUMS`.
The FFmpeg recipe uses `--enable-gpl`, `--enable-libdvdread`,
`--enable-libdvdnav`, and `--enable-libbluray`. It builds using the CPU count
reported by `nproc`. Allow build space and memory for parallel compilation.
The standalone FFmpeg prefix allows the distribution FFmpeg to remain at its
own path. Adding an alternate FFmpeg to `PATH` does not change the archive
scripts' selection.

For a staging check without `sudo`, use a fresh directory and keep the same
configured prefix. Put the assignment on the `make` command line so the
recursive FFmpeg install receives it.

```bash
stage=$(mktemp -d)
make install-ffmpeg DESTDIR="$stage"
make install-disc-archive-tools DESTDIR="$stage"
"$stage/opt/ffmpeg-dvd/bin/ffmpeg" -version
PATH="$stage/usr/local/bin:$PATH" "$stage/usr/local/bin/dvd-verify" --help
```

Running the staged archive scripts on media still uses `/opt/ffmpeg-dvd/bin`
on the running system. To test a candidate FFmpeg and the scripts together at
their default paths, install both in an isolated Debian system.

## Check the live installation

```bash
/opt/ffmpeg-dvd/bin/ffmpeg -version
/opt/ffmpeg-dvd/bin/ffprobe -version
/opt/ffmpeg-dvd/bin/ffmpeg -hide_banner -demuxers | grep -w dvdvideo
/opt/ffmpeg-dvd/bin/ffmpeg -hide_banner -protocols | grep -w bluray
command -v dvd-extract dvd-verify dvd-ifo-dump dvd-gallery-nav \
  bluray-extract bluray-verify bluray-info
dvd-verify --help
bluray-extract --help
```

Expect the pinned FFmpeg version, the DVD-Video demuxer and Blu-ray protocol,
and commands under the intended `BINDIR`. If a checkout and an installation
coexist, run `./scripts/dvd-extract` or `./scripts/bluray-extract` to use the
checkout scripts. Build the checkout's helpers first. The checkout scripts
prefer their built helpers and otherwise look on `PATH`. Rebuild and reinstall
to update the installed copies. Follow the [operations examples](OPERATIONS.md)
on a readable sample in a new output directory for an end-to-end check.

## Uninstall or restore an earlier version

Use the same `PREFIX` or `BINDIR` used for installation. With the default paths,
`sudo make uninstall` removes the project utilities in `/usr/local/bin`.
It leaves the specialized FFmpeg installation in `/opt/ffmpeg-dvd`.
For removal of that dedicated tree and for rollback of either component, follow
the [maintenance procedure](MAINTENANCE.md#rollback-and-removal).

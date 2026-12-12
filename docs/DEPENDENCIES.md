# Dependencies

This document records the external software used to build, run, and test
disc-archive-tools.

The versions listed below are the versions used during development and
regression testing on Debian 12. They are not necessarily minimum supported
versions.

## Disc libraries and utilities

### libdvdread

- Tested version: 6.1.3
- Debian packages: libdvdread8, libdvdread-dev
- License: GPL-2.0-or-later, with separately licensed files in the upstream
  source distribution
- Use: linked into `dvd-ifo-dump`, `dvd-gallery-nav`, and the DVD-enabled FFmpeg build
- Source use:
  - `<dvdread/dvd_reader.h>`
  - `<dvdread/ifo_read.h>`
- Build linkage: `-ldvdread`

`src/ifo_dump.c` uses the public libdvdread API to inspect DVD IFO structures
and enumerate playable menu PGC candidates.

### libdvdnav

- Tested version: 6.1.1
- Debian packages: libdvdnav4, libdvdnav-dev
- License: GPL-2.0-or-later, with separately licensed files in the upstream
  source distribution
- Use: DVD navigation for FFmpeg and the project’s `dvd-gallery-nav` helper

### FFmpeg

- Tested version: 9.0.1
- License of tested build: GPL-2.0-or-later
- Use: external `ffmpeg` and `ffprobe` executables
- Not linked directly into disc-archive-tools code
- The unmodified FFmpeg 9.0.1 source archive, detached signature, and release
  signing key are vendored under `vendor/` so the tested build can be
  reproduced without downloading FFmpeg source separately

The tested FFmpeg build was configured as:

    --prefix=/opt/ffmpeg-dvd
    --enable-gpl
    --enable-libdvdread
    --enable-libdvdnav
    --enable-libbluray

The project uses the `dvdvideo` demuxer for DVD and the `bluray:` protocol
for Blu-ray. FFmpeg remuxes exposed streams, converts DVD LPCM to compatible
Matroska PCM, and exports DVD still-gallery PNGs. FFprobe reads metadata and
packets for verification. Both executables use the fixed installation paths
described in the [installation manual](ops/INSTALLATION.md#build-and-install).

### lsdvd

- Tested version: 0.17
- Debian package: lsdvd
- License: GNU GPL version 2
- Use: external executable
- Not linked into disc-archive-tools code

The DVD implementation uses `lsdvd -c` to enumerate titles and chapters for
extraction and verification.

### bd_list_titles

- Debian 12 package: [libbluray-bin](https://packages.debian.org/bookworm/amd64/libbluray-bin/filelist)
- Use: optional external executable for manual Blu-ray inspection

See the [Blu-ray operations example](ops/OPERATIONS.md#blu-ray) for usage.
This inspection tool runs independently of the project's FFmpeg build.

### libbluray

- Tested version: 1.3.4
- Debian packages: libbluray2, libbluray-dev
- License: LGPL-2.1-or-later, with separately licensed upstream files
- Use: Blu-ray protocol support in FFmpeg, playlist inventory and transport
  reading in the `bluray-info` helper
- FFmpeg and `bluray-info` link to the system libbluray library

### libudfread

- Tested version: 1.1.2
- Debian packages: libudfread0, libudfread-dev
- License: LGPL-2.1-or-later, with separately licensed upstream files
- Use: `bluray-info` checks playlist inventory in ISO images

## Runtime dependencies

### Bash

- Tested version: 5.2.15
- Use: interpreter for the shell scripts

### Python 3

- Tested version: 3.11.2
- Use: interpreter for the DVD and Blu-ray Python entry points, shared
  implementations, the regression tools, and the experimental browser prototype
- Third-party Python packages: none

The Python programs currently use only the standard library.

### Standard Unix utilities

The shell scripts and Makefile use ordinary system utilities including:

- mkdir
- rm
- install
- dirname
- mv
- nproc
- sha256sum

On the Debian 12 development system these are provided by GNU coreutils where
applicable. Older workflows used GNU awk 5.2.1. Python parses `lsdvd` output in
the current DVD workflow.

## Build and test dependencies

### GNU Make

- Tested version: 4.3
- Use: build, installation, cleanup, and regression-test orchestration

### C compiler

- Tested compiler: GCC 12.2.0
- Use: builds the DVD and Blu-ray C helpers and compiles the vendored FFmpeg

### C library

- Tested environment: Debian glibc 2.36
- Use: normal C runtime and standard library

### Build and operator tools

- GNU tar and XZ Utils unpack the vendored source. NASM and pkg-config
  support the documented FFmpeg build on Debian 12 x86-64.
- GnuPG and `gpgv` perform the documented release-key and detached signature
  check. The Makefile invokes `sha256sum` for the vendored-file checksum check.
- Git acquires the checkout and records the project revision. `rsync` is used
  by the documented backup and restore drill. These are operator tools.

## Dependency relationship

disc-archive-tools vendors the unmodified FFmpeg 9.0.1 source archive and
its verification materials under `vendor/`. Compiled FFmpeg binaries are not
vendored.

The disc libraries, `lsdvd`, build tools, and other runtime utilities are
supplied by the operating system.

The important dependency relationships are:

- `dvd-ifo-dump` is compiled and linked against libdvdread.
- FFmpeg and ffprobe are invoked as separate executables.
- lsdvd is invoked as a separate executable.
- Bash and Python are script interpreters.
- Standard Unix utilities are invoked as separate commands.
- `dvd-gallery-nav` links against libdvdread and libdvdnav to discover and trace
  interactive still galleries. The DVD-enabled FFmpeg build also uses both libraries.
- `bluray-info` links against libbluray and libudfread. FFmpeg uses libbluray
  for the `bluray:` reader.

## Provenance and licensing

This dependency inventory is part of the project's release audit.

Before the first release, the project license, required notices, upstream
attribution, redistribution requirements, and any source-derived material
must be reviewed against the licenses of the dependencies above.

The existence of a dependency in this document does not by itself imply that
its license applies to every file in disc-archive-tools.

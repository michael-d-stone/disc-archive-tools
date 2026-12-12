# Maintenance

## Build and test targets

Run from the repository root. Use a separate checkout for candidate versions.

| Target | Effect |
| --- | --- |
| `make` or `make disc-archive-tools` | Builds the three project C helpers. |
| `make install` or `make install-disc-archive-tools` | Installs the helpers and scripts from the current checkout. Requires the helpers to have been built first. |
| `make ffmpeg` | Checks vendored file hashes, recreates the FFmpeg build tree, configures it, and compiles FFmpeg and FFprobe. The detached signature check is a separate [installation step](INSTALLATION.md#authenticate-the-vendored-ffmpeg-source). |
| `make install-ffmpeg` | Installs the already configured FFmpeg build under its configured prefix. Use an absolute `DESTDIR` for staging because this target runs a sub-make inside the FFmpeg build tree. |
| `make test` | Runs the Python regression suite. Some cases use compiled helpers or FFmpeg and can skip if the required local program or headers are missing. Most media paths use synthetic or mocked inputs. |
| `make test-fixtures` | Checks existing extraction manifests against the Annette and Seinfeld fixture expectations. It reads existing reports and does not extract media. |
| `make clean` | Removes the three built project helpers from the checkout. The FFmpeg build tree and installed files remain in place. |
| `make uninstall` | Removes project utilities at the selected `DESTDIR` and `BINDIR`. The installed FFmpeg tree and archive data remain in place. |

## Regression checks

Run the following before replacing a known-working installation. Record the
checkout revision, operating system, dependency versions, count and status of
tests, and details of any skips.

```bash
make disc-archive-tools
make test
```

For `make test-fixtures`, the default directories are `test_dvd_extract/`
for Annette and `test_seinfeld_extract/` for Seinfeld season 1 disc 1. Each
must contain a `manifest.json` from the corresponding extraction. To test
without using those default paths or touching existing archives, extract in
empty staging roots. The paths below are examples for the owner to supply.

```bash
fixture_stage=$(mktemp -d)
./scripts/dvd-extract "/path/to/Annette.iso" "$fixture_stage/annette"
./scripts/dvd-extract "/path/to/Seinfeld S1D1.iso" "$fixture_stage/seinfeld"
tests/test-dvd-extract.py tests/fixtures/annette.json "$fixture_stage/annette"
tests/test-dvd-extract.py tests/fixtures/seinfeld-s1d1.json "$fixture_stage/seinfeld"
```

The fixture expectations contain metadata and counts. A passing fixture check
shows that the saved result matches those expectations. Use a fresh extraction
and verification and retain the logs to validate a new build. If using a prior
archive for a recheck, restore a working copy first. For the fixture script to
read a fresh result as `manifest.json`, start the extraction in an empty root.

## Upgrade the toolchain

1. Preserve the current project revision, vendored sources and verification
   materials, toolchain record, and known-good binaries or a recoverable
   installed system image. Record the baseline on representative DVD and
   Blu-ray sources, including menus and galleries, selected playlists, and
   any known timestamp or codec-parameter cases. Keep the exact same readable
   inputs for the candidate runs.
2. Authenticate a new FFmpeg tarball with its upstream release key and detached
   signature. Verify the signing fingerprint from a trusted upstream record.
   In a separate checkout, update the candidate archive, signature, key
   material if it changed, checksum list, and version together. Keep the
   known-good checkout and build available. Treat each change to libdvdread,
   libdvdnav, libbluray, or libudfread as an explicit candidate as well, and
   record the exact package builds used. Changing several libraries together
   makes it harder to attribute behavioral differences.
3. Install the candidate into an isolated system with the ordinary runtime
   paths. On that system check both disc capabilities and run automated tests,
   fixture checks, and end-to-end extraction and verification in new staging
   directories. Test the owner acceptance cases below when the change affects
   them. In a current-system `DESTDIR` staging install, calling the staged
   FFmpeg directly tests that binary. Calling the staged archive scripts still
   uses the current system's `/opt/ffmpeg-dvd/bin`.
4. Compare discovered inventory, chapters, streams, warnings, timings, and
   the packet or sample evidence that each path records. Compare playback or
   decode results when needed. An output hash difference can reflect container
   changes. Investigate the cause before accepting it. Test rechecks of legacy
   names and receipts on copies. For a changed archive record schema, document
   which readers recognize each version and how operators can preserve prior
   evidence through upgrades and rollback.
5. Promote the candidate pin only after acceptance. Keep the prior software,
   dependency versions, and rollback procedure available. A current successful
   extraction demonstrates behavior for the tested sources and environment.
   Preservation claims still follow the scope of the applicable verification.

## Record the toolchain

Current receipts and manifests do not record the checkout revision, the exact
FFmpeg binary and build configuration, or the linked dependency versions.
Capture that information when commissioning an installation and keep a copy
with the archive. Logs can contain the FFmpeg invocation and banner when it
runs. They are per-attempt diagnostics and can be replaced on a retry.

Run this from the checkout used to build the installed utilities, with the
intended utility directory first on `PATH`. Set `evidence_parent` to a writable
folder for operational records, then keep the new directory with the archive's
backup inventory. When a different checkout or a local patch produced the
installed binaries, identify it before recording a revision.

```bash
(
  set -eu
  evidence_parent="/path/to/operational-records"
  record=$(mktemp -d "$evidence_parent/toolchain.XXXXXXXX")
  git status --short > "$record/checkout-status.txt"
  git diff --binary HEAD > "$record/checkout-changes.patch"
  {
    date -u +'%Y-%m-%dT%H:%M:%SZ'
    git rev-parse HEAD
    sha256sum vendor/SHA256SUMS
    uname -a
    cat /etc/os-release
    cc --version
    dpkg-query -W -f='${Package}\t${Version}\n' \
      libc6 libdvdread8 libdvdnav4 libbluray2 libudfread0 lsdvd \
      bash python3 coreutils make gcc nasm pkg-config
    /opt/ffmpeg-dvd/bin/ffmpeg -version
    /opt/ffmpeg-dvd/bin/ffprobe -version
    for command in dvd-archive dvd-extract dvd-title-extract dvd-menu-extract \
      dvd-gallery-extract dvd-verify dvd-ifo-dump dvd-gallery-nav bluray-archive \
      bluray-diagnose bluray-extract bluray-title-extract bluray-verify bluray-info; do
      sha256sum -- "$(type -P "$command")"
    done
    for binary in /opt/ffmpeg-dvd/bin/ffmpeg /opt/ffmpeg-dvd/bin/ffprobe \
      "$(type -P dvd-ifo-dump)" "$(type -P dvd-gallery-nav)" "$(type -P bluray-info)"; do
      sha256sum -- "$binary"
      ldd "$binary"
    done
  } > "$record/toolchain.txt" 2>&1
  printf 'Toolchain record %s\n' "$record"
)
```

Keep the exact checkout, relevant untracked inputs if any, build commands and
overrides, package versions, and test notes with this record. A Git revision and
binary hashes identify artifacts. Reproducing the binaries or their behavior
also depends on the compiler, libraries, configuration, and readable inputs.

## Rollback and removal

Stop archive jobs before changing installed tools. Restore a known-good
version of the utilities and FFmpeg with the matching runtime libraries.
Use the retained system image if the current system libraries differ from
the known-good environment. Preserve the current binaries or tree separately
if you may need to investigate a regression.

For the default utility installation, build in the intended rollback checkout,
then use that checkout's `make install-disc-archive-tools`. If versions install
different command names, use the outgoing checkout's `make uninstall` first.
Pass the same `PREFIX` or `BINDIR` overrides used for each installation.
For example, on a system with the recorded known-good libraries:

```bash
cd "/path/to/known-good-checkout"
make disc-archive-tools
sudo make install-disc-archive-tools
```

There is no project target for removing the separate FFmpeg installation. To
retire it reversibly, set `retired` to an unused sibling path and rename the
dedicated tree after confirming it is the installation you intend to retire.
Then restore the known-good complete tree with the original layout, or run
`make ffmpeg` and `sudo make install-ffmpeg` from the known-good checkout.

```bash
(
  set -eu
  test -d /opt/ffmpeg-dvd
  retired="/opt/ffmpeg-dvd.retired-$(date -u +%Y%m%dT%H%M%SZ)"
  sudo mv -T --no-clobber -- /opt/ffmpeg-dvd "$retired"
  test ! -e /opt/ffmpeg-dvd
  test ! -L /opt/ffmpeg-dvd
  printf 'Retired FFmpeg tree %s\n' "$retired"
)
```

If restoring a saved tree, use its actual location in the following command.
Check it has the expected binaries and libraries recorded for the earlier
build before making it active.

```bash
(
  set -eu
  known_good="/path/to/saved/ffmpeg-dvd"
  test -x "$known_good/bin/ffmpeg"
  test -x "$known_good/bin/ffprobe"
  test ! -e /opt/ffmpeg-dvd
  test ! -L /opt/ffmpeg-dvd
  sudo cp -aT -- "$known_good" /opt/ffmpeg-dvd
)
```

For full project removal, also run `sudo make uninstall` from the installed
revision with its original install paths. Retain the retired tree as long as
you need rollback, or remove that tree after confirming its contents are backed
up and no longer in use. After any rollback, repeat the
[installation checks](INSTALLATION.md#check-the-live-installation), compare the
toolchain record, and recheck a scratch copy of a representative archive.

## Validation record

The operations audit used Debian 12 x86-64 with the dependency versions in
the [inventory](../DEPENDENCIES.md). It covered a working checkout and an
isolated build and staging root on that host.

| Check | Result and scope |
| --- | --- |
| Vendored source and staged installation | Checksums and detached signature verified. `make ffmpeg` and `make disc-archive-tools` built from a scratch copy. Both installs staged successfully with an absolute `DESTDIR`. The staged FFmpeg 9.0.1 and FFprobe reported the expected build, and FFmpeg exposed `dvdvideo` and `bluray`. Staged `make uninstall` removed utilities at both default and custom prefixes, leaving FFmpeg in place. Utility reinstall and `make clean` behaved as documented. |
| Installed entry points and regression suite | Staged usage checks covered all 14 entry points and five representative error statuses. `make test` reported 69 passing tests with no skips. The utilities used the host's fixed-path FFmpeg for checks that invoked it. The installed `dvd-archive` and `bluray-archive` scripts differed from the checkout and were kept out of the staged utility checks. |
| Resume, restore, and locking | A simulated DVD interruption during remux and between MKV and receipt publication recovered on rerun. A synthetic Blu-ray MKV and manually prepared receipt exercised legacy naming, completed-item reuse, a relocated recheck, and rejection of altered bytes in a working copy. The restored evidence stayed intact. Held directory locks refused competing DVD and Blu-ray work. |
| Other synthetic media checks | The Blu-ray helpers enumerated a synthetic source and the extraction reported a playlist input-open failure from its incomplete authoring. Successful authored extraction remains a real-media check. The optional PCM-to-FLAC conversion and separate audio and video decode ran on a generated MKV. The toolchain record command captured installed binary identities and build settings. |
| Browser prototype | The handler returned the expected page, HTTP 206 bytes and HTTP 416 for an invalid range against a disposable file. The sandbox denied the loopback socket, so an actual browser and LAN check remain open. |
| DVD fixture manifests | `make test-fixtures` could not read the Annette manifest. A separate invocation for the Seinfeld fixture also found its manifest missing. These checks require the previously extracted manifests or the corresponding readable DVD sources. |

### Owner-side acceptance checks

- On a fresh Debian 12 system, use the full installation procedure and verify
  the live default paths. Run the regression and fixture commands above. Use
  readable images or disc directories from the two fixture discs. Physical
  discs are needed only if a readable copy must first be acquired.
- On representative DVD media, run the complete workflow and a separate
  recheck. Include a playable menu and a known indefinite still gallery, open
  the HTML offline, and compare the relevant controls and exits with the disc.
  On staging, interrupt an extraction, resume it, and save the recheck and
  log. Record which disc cases and warnings were exercised.
- On readable Blu-ray media, run diagnosis, selected extraction, and the same
  selected recheck. Include an ordinary playlist and, when available, a
  previously documented correction case. Compare the retry evidence and play
  the output. Retry and playback claims should name the media and player used.
- Run the [restore drill](VERIFICATION.md#back-up-relocate-and-restore) using
  the intended backup filesystem and a disposable archive. Test a source-based
  recheck on the restored working copy. If you use the experimental browser
  prototype, run its real-device instructions on a trusted LAN using a readable
  test ISO and record byte-range success independently of disc playback.

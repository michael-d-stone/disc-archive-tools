# Troubleshooting

Start with the exact command, source and output paths, exit status, and printed
verification result path. Save the relevant report, sidecar, and log before
rerunning. Relaunches can replace per-item logs and update completion receipts.
Work in staging when you need to preserve existing evidence unchanged.

## DVD title is truncated or has missing chapters

1. Compare `lsdvd -c "$source_iso"`, the title log under `logs/`, and the title's
   `expected`, `observed`, and `source_comparison` entries in the receipt and
   result. A single authored chapter can be implicit in the MKV.
2. Look for `Retrying by chapter` and the recorded join packet counts. A
   bounded read can recover media after a continuous read stops early. The
   comparison can also fail if the bounded read drops content exposed by the
   continuous read. An authored duration warning with a passed comparison
   leaves the reason for the difference open.
3. If either source read is incomplete or the comparison fails, preserve the
   evidence and original input. Treat a playable prefix as an unverified
   derivative until a complete extraction passes on staging.

## DVD non-monotonic DTS

Look in the affected title or menu log for the initial error and the retry
commands. The first targeted retry uses the source's original timestamps and
explicitly unwraps matching 33-bit MPEG clock cycles. If that retry does not
resolve the issue, the extractor can retry without `-xerror`, rejects other
reported errors, and still requires source comparison before publication.
Check `mpeg_clock_wraps` and `timestamp_adjustments` in `source_comparison`.
If the comparison fails, keep the log and stop at the failed result. Manual
retiming can change timing and produces a separate derivative.

## Blu-ray repeated timestamps or clip-boundary errors

1. Run `bluray-diagnose "$source_bd"` and find the selected playlist in
   `bluray-info "$source_bd"`. Compare the reported clip in/out times with the
   playlist's `logs/playlist_NNNNN.log` and its receipt's
   `timestamp_correction`, if present.
2. Look for forward-wrap adjustment, backward reset at an identified video
   packet, or filtered MPEG-2 recovery. A failed comparison can indicate a
   missing or different payload, timing field, or boundary. The specific
   comparisons and what a recheck repeats are in
   [Verification](VERIFICATION.md#blu-ray-playlists).
3. If recovery fails, retain the source and report. Continue with independent
   supported playlists if appropriate. Deduplicating packets or forcing
   timestamps can discard authored media or change playback timing.

## Unexpected playlist count or no usable playlists

Compare `bluray-diagnose`, `bluray-info`, and the authored five-digit MPLS
identifiers. For a directory source, inspect `BDMV/PLAYLIST` and the backup
metadata under `BDMV/BACKUP`. The helper and wrapper check that libbluray's
inventory agrees with authored playlist numbers. Keep the source unchanged
if they disagree and diagnose from a copy. Removing or renaming authored MPLS
files changes the evidence used for inventory and fingerprinting.

Repeated clip ranges, loops, and similar playlists are advisory findings. A
possible duplicate can differ in chapters or represent a real extra. An
operator selection should follow what the disc contains and the archive's
intended scope. The pinned FFmpeg `bluray:` reader can also report
`0 usable playlists` after project inventory succeeded. It first asks
libbluray for a relevant playlist of at least three minutes, even when passed
an explicit playlist number. If that gate fails, preserve the source and
record the input-open failure. A playlist review alone does not prove the
reader will open it.

## Missing video dimensions or audio sample rate

Read the failing playlist log for `dimensions not set`, `sample rate not set`,
header failures, or corrupt packets. The extractor automatically retries the
first two signals with larger input probing and retains that setting in the
related retry path. Its MPEG-2 padding recovery applies to a specific supported
layout. If the log still shows an input or comparison failure, keep it with
the result and stop. Forcing a guessed codec parameter can hide the symptom
while leaving the MKV unreadable or incomplete.

## Receipt or checksum mismatch

1. Compare the source fingerprint in the sidecar and result. The absolute
   source path can differ after a move. Changing bytes, in-scope filenames,
   or from an ISO to a directory changes the identity used by the verifier.
2. Confirm the exact MKV basename and adjacent receipt, then hash the MKV with
   `sha256sum -- "$mkv"` after setting `mkv` to the affected file. Compare with
   the trusted receipt or backup checksum list. Check hidden naming metadata
   and whether a prior verification marked the receipt `incomplete`.
3. Restore a matching copy or re-extract into a fresh archive with the
   matching source. Stop before replacing the only copy or altering a receipt
   to match new bytes. A changed checksum is evidence that needs a cause.

## Gallery is pending or export is unsupported

Use the export command in the terminal output or in the pending entry's
`command` field. Check `dvd-gallery-nav inventory SOURCE` and `trace` with the
affected title and chapter if the exporter fails. Inspect the gallery manifest,
HTML, and PNG inventory and run `dvd-verify SOURCE OUTPUT` after export. If timed
stills, buttons, or an unreachable chapter are reported, keep the original
source for that interaction. An existing invalid gallery destination requires
a fresh staging export or restoration from backup.

## Extraction interrupted, output busy, or result missing

- Wait for the old command and child processes to exit. Repeat the original
  extraction with the same source, output root, and selection. A temporary MKV
  is validated and then renamed into place. The receipt is a separate write,
  so interruption can leave a final MKV without a matching receipt. Regular
  failure paths clean up work files. A hard interruption can leave hidden
  `*.part`, `.chapters-*`, `.playlist_*`, `.gallery-*`, `.manifest.*`, or
  sidecar temporary files. Keep them out of the permanent archive after
  confirming no process owns them and saving useful evidence.
- DVD extraction holds a directory lock while processing a title or menu
  directory. DVD verification locks that directory per MKV. Blu-ray
  extraction and recheck lock `titles/` where it exists, as separate steps.
  These are nonblocking advisory locks. Naming, inventory, gallery work, and
  the complete extract-then-verify workflow do not share an archive-wide lock.
  Use distinct roots for concurrent jobs. For a busy or mixed result, stop
  competing work and recheck after the path is quiet.
- A missing result can mean discovery stopped early, the directory could not
  be written, or its filesystem does not support manifest publication with
  hard links. Check the terminal error, free space, permissions, and output
  filesystem. Preserve the work and old result and copy to a supported local
  filesystem before retrying.

## Disc or source cannot be read

Confirm the input is a readable ISO or intact directory, then run `lsdvd -c`
and `dvd-ifo-dump --candidates` for DVD, or `bluray-diagnose` for Blu-ray. Check
the source file or directory permissions and the first discovery or reader
error. I/O errors, unreadable metadata, or encryption can originate before
extraction. Stop and resolve readability in your acquisition workflow or
restore a known-good source. Keep the original evidence until the replacement
source has been independently identified and checked.

## Missing dvdvideo demuxer or Blu-ray protocol

Run the [installation checks](INSTALLATION.md#check-the-live-installation)
using the absolute paths under `/opt/ffmpeg-dvd/bin`. Compare the FFmpeg
configuration and linked libraries with your build record. A working system
`ffmpeg` command on `PATH` does not demonstrate that the tools' fixed paths
are usable. Rebuild and reinstall the specialized build, or restore the known
good pair, before diagnosing media errors.

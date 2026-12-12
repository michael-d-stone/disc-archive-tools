# Verification and archive integrity

Keep the original readable ISO or complete disc directory. The archive is the
readable source, extracted media, inventory, and evidence together. A verified
MKV establishes specific properties of a title or playlist. Authored menus,
disc navigation, and features outside that comparison remain in the source.

## What the checks establish

| Check | Evidence and limits |
| --- | --- |
| Source fingerprint | SHA-256 identifies a readable ISO by all of its bytes. A DVD directory fingerprint records the names and hashes of immediate `.IFO`, `.BUP`, and `.VOB` files in `VIDEO_TS`. A Blu-ray directory fingerprint records relative paths and hashes of regular files under `BDMV` and rejects symlinks within that tree. Files outside these directory scopes still belong in a complete source backup. A fingerprint can identify a damaged or incomplete input just as it can identify a good one. |
| Output SHA-256 | A matching hash establishes byte equality with the recorded output, within the integrity of the reference record. It says nothing by itself about which source media was captured. |
| Completion receipt | A JSON sidecar binds the source fingerprint, output filename, and output hash. Blu-ray also binds the playlist number. Later versions and some recovery paths record checks and status. The receipt is local evidence and is neither signed nor a record of the complete toolchain. |
| Inventory | Checks for expected outputs against the source inventory and flags missing or unexpected MKVs in the checked directories. Blu-ray selection limits required outputs to the selected playlists and skips known unselected MKVs. An MKV outside that inventory can still fail a selected recheck. |
| Media probing | Records media structure such as recognized streams, chapters, and duration. It establishes what FFprobe can read within the checks for that format. |
| Packet and timestamp comparison | Where implemented, compares exposed packet payloads and order and checks documented timing fields within tolerance. The source demuxer and enabled comparison path define the scope. |
| Full decoding | A separate check that the chosen decoder can process the tested streams to the end. The archive workflows do not do a full audio and video decode. DVD LPCM sample comparison does decode the relevant audio. |
| Playback | A separate check of rendering, stream selection, seeking, and navigation for the chosen player or device. Menu MKVs, gallery HTML, and playback of the original disc test different behavior. |

## DVD titles, menus, and galleries

`dvd-verify SOURCE OUTPUT` inventories the source again and checks receipts
and MKV hashes. It compares the MKV with media exposed by the DVD demuxer.
The comparison checks stream layout, matches copied packet payloads in order
using SHA-256, and rejects missing, extra, or corrupt packets within its scope.
DVD LPCM is compared as decoded samples normalized to signed 32-bit PCM,
with sample count and timing checked across different packet boundaries.
The title workflow uses the FFmpeg DVD demuxer's default playback angle (1).
Alternate angles and disc navigation remain part of the readable source.

- Copied video comparison checks PTS and available packet duration, using a
  source-to-output offset established by video. Other copied streams also
  compare DTS where available. PTS is presentation time and DTS is decode
  time. A field present on only one side fails. PTS must be available. Whole
  cycles of the 33-bit MPEG clock can be normalized and are recorded. Packet
  timing differences over 3 ms fail. Differences in recorded timestamp fields
  above 1.1 ms and within tolerance are reported, as are clock-wrap transitions.
  PCM sample timing also uses a 3 ms tolerance after alignment.
- Titles also check authored chapter count and usable runtime. A single
  authored chapter can be implicit in the MKV. A duration discrepancy outside
  `1 second + 0.15% of authored duration` can appear as a warning when source
  comparison succeeds. It leaves the cause unresolved. An incomplete or
  mismatching continuous read can trigger bounded chapter comparison for a
  multi-chapter title. That path checks chapter starts against mapped video
  timing within 150 ms and checks that the output also retains the prefix
  exposed by the continuous read. Extraction checks packet counts if it has
  to join separately remuxed chapters.
- DVD rechecks repeat the source comparison, even for valid legacy sidecars.
  Receipt versions 1, 2, and 3 are recognized. Matching older receipts can be
  rewritten as version 3 with current comparison results. Outputs with no
  usable receipt remain unverified. Re-extract into staging if you need new
  evidence for a pre-receipt archive.
- For an exported gallery, verification retraces the source navigation and
  checks the graph and regenerated HTML against the export. It checks each
  required PNG's signature and recorded checksum. It does not re-extract
  pixels for comparison with the source. A pending gallery counts as a failure
  until exported and verified. Use the source for authored behavior outside
  the supported gallery controls.

## Blu-ray playlists

`bluray-verify SOURCE OUTPUT` reads the inventory through libbluray and checks
it against the authored MPLS identifiers. It matches source and output hashes
via version 1 receipts and checks the MKV's stream inventory and codec names,
authored languages where present, chapter starts within 150 ms, and runtime
within `1 second + 0.15% of authored duration`. In the ordinary path, the packet
scan checks that each stream's available DTS values are finite and strictly
increasing. Missing DTS values are skipped. This does not establish equality
of the source and MKV packet payloads, counts, or timelines.

Some extraction retries have stronger source checks before publication. The
receipt and playlist log show whether such a retry ran.

| Extraction path | Extra comparison at extraction | Later resume or recheck |
| --- | --- | --- |
| Supported two-clip forward wrap | Compares every exposed audio and video packet in order against the source using payload hashes and mapped PTS, DTS, and duration within 2 ms. | Checks receipt, output hash, metadata, and ordinary DTS scan. The source packet comparison is extraction evidence. |
| Supported backward video reset | Locates the first affected packet at the authored clip boundary and compares audio and video payloads in order and mapped timing within 2 ms. For VC-1 video in this path, the comparison uses stored DTS and duration. Independent video PTS is outside its scope. | Checks receipt, output hash, metadata, and ordinary DTS scan. Inspect the receipt and log for the original correction evidence. |
| Supported MPEG-2 presentation recovery | For the supported two-clip MPEG-2/AC-3 layout, the retry can remove transport padding after unresolved probing or failed forward-wrap verification. It checks coverage of the authored ranges and compares every exposed audio and video packet in order against the filtered input. The check compares stored PTS within 2 ms and includes opening non-keyframes. | Checks the receipt's recorded comparison fields, stored PTS availability and packet counts, and increasing non-video PTS. Reordered MPEG-2 video PTS is allowed in decode order. It checks the output against the recorded evidence without repeating the source payload comparison. |

Correction paths are scoped to the layouts and streams the extractor
recognizes. The ordinary path recognizes MPEG-1/2, H.264, HEVC, and VC-1 video,
the mapped MPEG audio, PCM, AC-3, E-AC-3, TrueHD and DTS stream types, and
Presentation Graphics subtitles. A recognized code allows an extraction
attempt. The reader, stream layout, and Matroska muxer still have to handle it.
Multiple angles, interactive or timed stills, secondary streams, unsupported
codecs, and incompatible stream changes can cause a playlist to fail. Blu-ray
menus, interactive graphics, and BD-J behavior remain with the source. The
report lists navigation counts and interactive-graphics playlist identifiers.
A selected recheck covers the requested playlists and their applicable checks.
Use the `selection` field before making a whole-disc claim.

## Read the records

- The root `manifest.json` is the first published result, which may describe
  a partial or failed run. The printed `verified-YYYY-MM-DD-HHMMSS-UTC.json`
  filename, with a collision suffix when necessary, identifies a later run.
  Read `format`, `version`, `source`, `summary`, and every relevant `files`
  entry. DVD-Video manifests are version 2 and Blu-ray manifests are version 1.
  Source paths show where that check ran. Fingerprints bind the source bytes
  and in-scope relative names independently of the recorded absolute path.
- Check the command exit status and look for `verified`, `error`, `warnings`,
  `status`, and any Blu-ray `selection`. A DVD pass can have warnings. A
  pending, missing, unexpected, or unverified entry needs review. Discovery or
  filesystem errors can prevent a result from being published at all.
- Keep the original result, dated results, adjacent receipts, naming record,
  and extraction logs. A recheck publishes a new result and may update a
  receipt. DVD verification can refresh receipt contents on pass or mark a
  comparison failure incomplete. Blu-ray verification can mark a matching
  receipt incomplete after metadata or timestamp failure. Use a working copy
  when evidence needs to stay byte-for-byte fixed.

Read a result or receipt with a text editor or `python3 -m json.tool FILE`.
Use the exact result path the command printed when investigating a recheck.

For a separate audio and video decode of an MKV, use the command below. Save
the command, exit status, and diagnostics with the results of any playback
tests. Check the needed subtitles, chapter seeks, menus, and gallery controls
in the player separately.

```bash
/opt/ffmpeg-dvd/bin/ffmpeg -nostdin -v error -xerror -i "/path/to/title.mkv" \
  -map '0:v?' -map '0:a?' -f null -
```

## Back up, relocate, and restore

Preserve the original readable ISO or full disc directory, MKVs, gallery files,
all manifests and receipts, the naming record, logs, and the
[toolchain record](MAINTENANCE.md#record-the-toolchain). Put a copy of the
toolchain record under `archive/records/` before running the drill so it is
included in the backup. Extraction output and gallery exports can be regenerated
from supported readable sources and a working toolchain. The original files
and their run history are the evidence of what happened at the time. Keep
derivatives and fresh extraction results separately. Keep the trusted checksum
list independently of the copy it checks.

Stop all jobs first. The example expects a self-contained source, with no
symlinks needed to reach disc files outside the source tree. Use the ISO or
full disc root as `source_path`. Use fresh directories on the intended backup
and restore filesystems. For active archives use a Linux filesystem that
supports hard links, atomic rename, directory locking, case-sensitive names,
and files as large as the source and output. Manifest publication uses a hard
link to make each new report visible without replacing a previous one.

```bash
source_path="/path/to/Disc 1.iso"
archive="/path/to/archives/Disc 1"
backup="/path/to/backup/Disc 1"
restore="/path/to/restore/Disc 1"

(
  set -euo pipefail
  mkdir -- "$backup"
  mkdir -- "$backup/source" "$backup/archive"
  rsync -aH -- "${source_path%/}" "$backup/source/"
  rsync -aH -- "${archive%/}/" "$backup/archive/"
  # Check that source and archive bytes were copied before recording hashes.
  changes=$(rsync -aHnci --delete -- "${source_path%/}" "$backup/source/")
  if [[ -n $changes ]]; then printf '%s\n' "$changes" >&2; exit 1; fi
  changes=$(rsync -aHnci --delete -- "${archive%/}/" "$backup/archive/")
  if [[ -n $changes ]]; then printf '%s\n' "$changes" >&2; exit 1; fi

  cd -- "$backup"
  find source archive -type f -print0 | LC_ALL=C sort -z | \
    xargs -0 -r sha256sum -- > SHA256SUMS
  sha256sum -c SHA256SUMS

  mkdir -- "$restore"
  rsync -aH -- ./ "$restore/"
  cd -- "$restore"
  sha256sum -c SHA256SUMS
  find source archive -type f -print0 | LC_ALL=C sort -z | \
    xargs -0 -r sha256sum -- | cmp - SHA256SUMS
)
```

The rsync comparisons use `-n` for dry run. Treat any reported difference or
checksum failure as a reason to stop and investigate. Keep the previous copy
until the restore has passed. Check files against the independently held
checksum record if the backup's own `SHA256SUMS` is in doubt.

To also verify source correspondence, copy the restored archive into a fresh
writable working directory and give the verifier the restored source path.
For a selected Blu-ray archive, take the playlist numbers from the prior
result and use `bluray-verify` with those flags in place of `dvd-verify`.

```bash
(
  set -eu
  mkdir -- "$restore/working-archive"
  cp -a -- "$restore/archive/." "$restore/working-archive/"
  restored_source="$restore/source/$(basename -- "$source_path")"
  dvd-verify "$restored_source" "$restore/working-archive"
)
```

Compare the new result with the original evidence. Retain the recheck results
alongside the original history under a new name or in a separate evidence copy.

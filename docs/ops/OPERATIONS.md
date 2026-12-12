# Operations

Start with an already-readable ISO or disc directory. For directories, give the
disc root or its `VIDEO_TS` (DVD) or `BDMV` (Blu-ray) directory. Disc acquisition
and decryption are separate jobs. Keep the source unchanged during extraction
and verification. Use one output root per disc, outside the source tree, and
run one job at a time against that root.

## DVD-Video

```bash
source_iso="/path/to/DVD Disc 1.iso"
archive="/path/to/archives/DVD Disc 1"

lsdvd -c "$source_iso"
dvd-ifo-dump --candidates "$source_iso"
dvd-extract "$source_iso" "$archive"
dvd-verify "$source_iso" "$archive"
```

`dvd-extract` runs titles, playable menus, and verification in that order. It
stops on a failing step. The extraction copies exposed streams into Matroska
and converts DVD LPCM to Matroska-compatible PCM without changing the samples.
The separate `dvd-verify` command is a recheck. Save the result path it prints.

Extract the parts separately using the same archive layout. These commands
also work with a DVD directory as `source_iso`.

```bash
dvd-title-extract "$source_iso" "$archive/titles"
dvd-menu-extract "$source_iso" "$archive/menus"
dvd-verify "$source_iso" "$archive"
```

Playable DVD menu PGCs (program chains) become MKVs containing their exposed
media. Keep the readable source to access authored menu buttons and navigation.

### Interactive still galleries

When extraction recognizes a title as a confirmed gallery, it skips the title
MKV and prints an export command. Use the printed title number and destination.
For example, if title 7 is pending:

```bash
dvd-gallery-extract "$source_iso" 7 "$archive/galleries/title_007"
dvd-verify "$source_iso" "$archive"
```

Open `galleries/title_007/index.html` from the archive in a browser. Keep the
PNG images, HTML, and gallery manifest together. Supported indefinite stills
hold until input. Chapter and menu controls follow the traced behavior,
including supported jumps between gallery titles. A destination shown for a
DVD menu exit can be played from the original source. Timed stills, on-screen
DVD buttons, and other unsupported gallery behavior can prevent export. An
unexported gallery remains pending and makes `dvd-verify` fail. The exporter
checks an existing destination and returns an error if it fails verification.
For repairs, stage a fresh export separately and keep the old evidence.

## Blu-ray

Playlist extraction and verification are available for supported layouts on
readable discs. See [verification coverage](VERIFICATION.md#blu-ray-playlists)
for the limits of playlist MKVs and navigation preservation.

```bash
source_bd="/path/to/Readable Blu-ray"
archive="/path/to/archives/Blu-ray Disc 1"

bluray-diagnose "$source_bd"
# Optional independent inventory from Debian's libbluray-bin package.
bd_list_titles -a -l "$source_bd"
bluray-extract --playlist 00800 --playlist 00801 "$source_bd" "$archive"
bluray-verify --playlist 00800 --playlist 00801 "$source_bd" "$archive"
```

Use an ISO or the directory that contains `BDMV` with `bd_list_titles`.
`bluray-diagnose` reports runtime, chapter count, repeated segments, overlaps,
short items and possible duplicates. These are advisory. Review the playlist
contents before excluding an item. Repeat `--playlist NUMBER` to select
multiple authored playlists. Pass the same selection to a separate recheck.
The report records selected and unselected numbers and leaves unselected
outputs in place. Unknown playlist numbers fail before extraction.

Omit the selection for the full discovered inventory. This can fail on a disc
with unsupported playlists, even if other playlists were successfully saved.
Use `bluray-title-extract` when you want extraction and completion receipts
without a root verification report.

```bash
bluray-extract "$source_bd" "$archive"
# Or, for extraction only
bluray-title-extract "$source_bd" "$archive"
```

## Output layout and names

| Path under the archive root | Contents |
| --- | --- |
| `titles/` | DVD title or Blu-ray playlist MKVs and their adjacent `*.mkv.receipt.json` files. |
| `titles/.disc-archive-naming.json` | Persistent naming choice for new and resumed archives. |
| `menus/` | DVD playable menu MKVs and receipts. |
| `galleries/title_NNN/` | DVD gallery HTML, PNGs, and gallery `manifest.json`. |
| `logs/` | Per-item FFmpeg commands and diagnostics, including retries. DVD uses the MKV stem for the log filename. Blu-ray uses `playlist_NNNNN.log`, without the disc prefix. |
| `manifest.json` and `verified-*-UTC*.json` | First published verification result and subsequent results. A result can record failures. |

New MKVs use a normalized ISO or directory name, for example
`disc_1_title_001.mkv`, `disc_1_vts_001_lu_001_pgc_001.mkv`, and
`disc_1_playlist_00800.mkv`. For `VIDEO_TS` and `BDMV`, the parent directory
provides the name. Normalization lowercases the name, turns whitespace into
underscores, drops characters outside `a-z`, `0-9` and `_`, and collapses and
trims underscores. Set `--name 'Disc 1'` on the first extraction for a stable
prefix or when the source name normalizes to an empty string. For `dvd-extract`,
put `--name` first. On later runs the stored naming choice takes precedence and
any supplied override must agree with it. Legacy unprefixed titles, playlists,
and existing unprefixed menus can keep those names. Keep filenames and the
hidden naming record when moving an archive.

## Interrupted jobs and resource use

Interrupt the foreground job with Ctrl-C and wait for the job and its child
processes to exit. Save any relevant logs before a rerun, since another attempt
can replace them. Rerun the same extraction with the same readable source,
archive path, and intended selection. The tools resume at the item level.
DVD reuse requires a matching receipt and fresh source comparison. Blu-ray
reuse requires a matching complete receipt, current media checks, and the
appropriate timestamp scan. An incomplete, missing, or mismatched item may
be re-extracted. If the reason is unclear, preserve a copy first and use the
[receipt troubleshooting procedure](TROUBLESHOOTING.md#receipt-or-checksum-mismatch).

Use `du -sh -- "$source_iso"` (or the source directory) and
`df -h -- "$(dirname -- "$archive")"` once the parent exists. Plan space for the
readable source, the final MKVs, and the largest in-flight item. A DVD chapter
retry can keep bounded chapter files alongside the joined MKV. A Blu-ray MPEG-2
retry can keep a filtered transport stream alongside the MKV. A failed attempt
can also coexist with the earlier output. Multiple playlists may reference the
same source clips, so all-playlist output can exceed the source size. Estimate
from a staged representative extraction for a large batch. Budget separately
for the backup and any conversion copies.

Fingerprinting reads the entire applicable source. Extraction and verification
can read source media or outputs again, and hashing, probing, and DVD PCM sample
comparison consume CPU as well as I/O. Terminals show byte or media progress and
live FFmpeg diagnostics. Redirected output uses ordinary status lines. Menu
progress may show elapsed media time when the duration is unknown.

## Optional FLAC derivative

After verification, use the actual verified MKV filename and a destination
outside the archive. For example, if FFprobe reports `pcm_s16le` or `pcm_s24le`
at stream index 1, convert that stream and copy the others.

```bash
input="/path/to/DVD archive/titles/disc_1_title_001.mkv"
converted="/path/to/derivatives/disc_1_title_001-flac.mkv"
/opt/ffmpeg-dvd/bin/ffprobe -v error -select_streams a \
  -show_entries stream=index,codec_name -of compact "$input"
/opt/ffmpeg-dvd/bin/ffmpeg -n -i "$input" -map 0 -c copy -c:1 flac "$converted"
```

Create the derivative's parent directory first. Add one `-c:<index> flac` per
selected PCM stream. `-n` makes FFmpeg refuse to overwrite an existing file.
The derivative has its own bytes and is outside the original MKV receipt.

## Installed command reference

`SOURCE` is a readable path. Optional destinations are relative to the current
directory when omitted. Python commands using argparse return 0 for `--help`
and 2 for argument syntax errors. The table specifies normal operation and
handled failure statuses. `dvd-extract` and the C helpers use their own usage
syntax. Check both the exit status and any printed verification result.

| Public workflow | Arguments and effects | Exit status |
| --- | --- | --- |
| `dvd-extract` | `[--name NAME] SOURCE [OUTPUT]`. Runs the full DVD workflow. Defaults to `dvd-extract/`. | 0 when all steps pass, otherwise nonzero from the failing step. Its own usage and missing-source errors return 1. |
| `dvd-title-extract` | `[--name NAME] SOURCE [OUTPUT]`. Writes titles, receipts and logs, and prints commands for pending galleries. `OUTPUT` is the title directory and defaults to `titles/`. | 0 on successful extraction, including pending gallery exports, or 1 on a handled failure. |
| `dvd-menu-extract` | `[--name NAME] SOURCE [OUTPUT]`. Writes menu MKVs, receipts, and logs. `OUTPUT` is the menu directory and defaults to `menus/`. Also uses the naming record under the sibling `titles/` directory. | 0 on successful processing, including an empty menu inventory, or 1 on a handled failure. |
| `dvd-gallery-extract` | `SOURCE TITLE OUTPUT`. Uses a one-based title number. Writes or verifies a gallery at the exact destination supplied. | 0 if exported or the existing export passes, 1 on usage or failure. |
| `dvd-verify` | `[--name NAME] SOURCE OUTPUT`. Takes an existing archive root. Publishes a result and can rewrite matching MKV receipts. | 0 for a nonempty expected inventory with all entries verified, including verified entries with warnings. 1 on failure, including pending galleries or an empty expected inventory. |
| `bluray-diagnose` | `SOURCE`. Prints advisory playlist review using source inventory without hashing the disc or creating archive files. | 0 for a successful inventory and review, 1 on a handled failure. |
| `bluray-extract` | `[--name NAME] [--playlist NUMBER ...] SOURCE [OUTPUT]`. Writes playlist MKVs, receipts, logs, and a verification result. Defaults to `bluray-extract/`. | Continues after individual playlist failures. Returns 0 if extraction and recheck succeed, 1 on a handled failure. |
| `bluray-title-extract` | `[--name NAME] [--playlist NUMBER ...] SOURCE [OUTPUT]`. Extraction only, with the same layout and default root as `bluray-extract`. | Continues after individual playlist failures and returns 1 if any fails. Returns 0 on success. |
| `bluray-verify` | `[--name NAME] [--playlist NUMBER ...] SOURCE OUTPUT`. Takes an existing archive root, writes a verification result, and can mark receipts incomplete. | 0 if the requested recheck passes, 1 on a handled failure. |

Each `--playlist` takes one number of one to five digits. Use a separate flag
for each number. The helper commands below can be useful when gathering
evidence. Diagnostic output can be partial on failure.

| Installed helper | Arguments, output, and exit status |
| --- | --- |
| `dvd-ifo-dump` | `[--candidates] SOURCE`. Prints DVD menu metadata, or playable `VTS LU PGC` triples with `--candidates`. Domain `VTS=0` is the video manager. The candidate mode returns 1 if discovery is incomplete. The human-readable mode can continue and return 0 after a title-set IFO fails to open, so inspect its text as well. Both return 1 for invalid usage or failure to open the DVD or read the video manager. |
| `dvd-gallery-nav` | `inventory SOURCE` prints candidate `gallery TITLE CHAPTER...` rows. `trace SOURCE TITLE CHAPTER ACTION` traces one-based positions. Actions are `entry`, `next`, `previous`, `root-menu`, `title-menu`, `return`, and `timeout`. Output includes `point still TITLE CHAPTER PGC CELL HOLD BUTTONS ASPECT`, `point exit DESTINATION`, or `point unavailable`. Returns 0 for a successful trace or a recognized unavailable action, 1 for usage or navigation failure. A candidate alone is insufficient to establish export support. |
| `bluray-info` | `SOURCE` prints JSON with disc navigation counts and playlist, chapter, clip, and stream metadata. An ISO inventory is cross-checked against MPLS files in the image. Returns 0 on success and 1 on usage, read, or inventory failure. The internal `--read-without-padding PLAYLIST SOURCE` mode requires five digits, writes binary M2TS to stdout and diagnostics to stderr, and can leave partial bytes on failure. The extractor uses it for a scoped recovery. |
| `dvd-archive` | Internal Python implementation loaded by the DVD wrappers. Direct invocation dispatches `title`, `menu`, `verify`, or `gallery` to the same handlers. Use the public commands above for operation. |
| `bluray-archive` | Internal Python implementation loaded by the Blu-ray wrappers. Direct invocation loads definitions and runs no workflow. Use the public commands above. |

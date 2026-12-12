# disc-archive-tools

`disc-archive-tools` is a collection of free and open-source tools for extracting and preserving the contents of optical media using standard, inspectable file formats.

The project supports DVD-Video extraction and verification. Initial Blu-ray playlist extraction and verification are available for testing against readable discs.

## Scope

The current DVD-Video tools operate on an already-readable DVD ISO image or DVD directory. DVD acquisition and decryption are not performed by `disc-archive-tools`.

Acquisition workflows may differ for other supported disc formats. For example, planned Audio CD support will use an existing secure-ripping tool rather than reimplementing secure audio extraction.

Current support:

- DVD-Video
- Blu-ray playlist extraction and verification, with unsupported cases reported

Planned support includes:
- Audio CD
- Video CD (VCD)
- Super Video CD (SVCD)
- DVD-Audio


### Planned browser playback

SlutTV will manage library metadata and embed a browser player for readable
disc ISOs, with navigation through the original disc menus. See the
[SlutTV ISO playback roadmap](ROADMAP.md#sluttv-iso-playback--planned) for
milestones and browser compatibility targets.

## Building on Debian 12

Install the required packages:

```bash
sudo apt update
sudo apt install \
  build-essential \
  libbluray-dev \
  libdvdread-dev \
  libdvdnav-dev \
  libudfread-dev \
  lsdvd \
  nasm \
  pkg-config \
  python3 \
  xz-utils
```

Build and install the included FFmpeg 9.0.1 source with DVD-Video and
Blu-ray protocol support:

```bash
make ffmpeg
sudo make install-ffmpeg
```

Build and install disc-archive-tools:

```bash
make disc-archive-tools
sudo make install-disc-archive-tools
```

The FFmpeg build is installed under `/opt/ffmpeg-dvd`. The disc-archive-tools commands are installed under `/usr/local/bin`.
Confirm the installed FFmpeg has both disc capabilities:

```bash
/opt/ffmpeg-dvd/bin/ffmpeg -hide_banner -protocols | grep bluray
/opt/ffmpeg-dvd/bin/ffmpeg -hide_banner -demuxers | grep dvdvideo
```

## Inspect a disc

List the titles and chapters on an already-readable DVD ISO or DVD directory:

```bash
lsdvd -c "/path/to/disc.iso"
```

For optional Blu-ray inspection on Debian 12, install the package that provides
`bd_list_titles`:

```bash
sudo apt install libbluray-bin
```

Point it at the directory containing `BDMV`:

```bash
bd_list_titles -a -l "/path/to/disc-root"
```

It also accepts a Blu-ray ISO directly:

```bash
bd_list_titles -a -l "/path/to/disc.iso"
```

`-a` lists all titles and `-l` includes language codes. The output shows
playlist numbers, runtimes, chapter counts, and clip counts. Blu-ray inspection
is available through this external tool.

## Blu-ray usage

Extract and verify every playlist from an already-readable Blu-ray ISO or the
directory containing `BDMV`:

```bash
bluray-extract "/path/to/disc-root" "/path/to/output"
```

`bluray-extract` writes playlist MKVs and source-bound completion receipts in
`OUTPUT/titles`, FFmpeg diagnostics in `OUTPUT/logs`, and a verification
manifest in `OUTPUT`. It continues after a playlist fails and exits with a
nonzero status if any playlist fails verification. An interrupted run can be
repeated and complete matching playlists are reused.

When run in a terminal, fingerprinting shows an animated byte-progress display.
Extraction shows a playlist progress meter while FFmpeg's normal diagnostic
output scrolls live above it; the complete FFmpeg transcript is also saved in
the matching `OUTPUT/logs/playlist_XXXXX.log`. Redirected output uses ordinary
progress lines instead of terminal control characters.

Use `bluray-title-extract SOURCE [OUTPUT]` for extraction alone and
`bluray-verify SOURCE OUTPUT` for a separate recheck. The default extraction
output directory is `bluray-extract/`. Verification preserves the first
manifest and writes timestamped results on later runs. Each verification reads
the original source and hashes the ISO or all files in `BDMV`.

To review playlists before extracting, run `bluray-diagnose SOURCE`. It
lists runtimes, chapter counts, repeated segments, overlapping clip ranges,
short items, and possible duplicates. Its findings are advisory. A short or
overlapping playlist can still be an extra or alternate cut you want to keep.

Use `--playlist` to select the numbers you want. Repeat the option to select
more than one. Pass the same selection to a separate verification run:

```bash
bluray-diagnose "/path/to/disc-root"
bluray-extract --playlist 00800 "/path/to/disc-root" "/path/to/output"
bluray-verify --playlist 00800 "/path/to/disc-root" "/path/to/output"
```

`bluray-title-extract` accepts the same option. The verification report lists
the selected and unselected playlists. Existing outputs for unselected
playlists stay in the archive. Omit the option to process the full disc.

The playlist metadata comes from libbluray. Authored chapter marks are written
to the MKV and checked alongside runtime, stream inventory, packet timestamps,
and checksums. For supported two-clip clock wraps or backward resets,
extraction retries with a video timestamp adjustment and compares every output
video and audio packet with the source before publishing. A backward reset
must match the authored clip boundary and identify the first affected packet
by byte position. For VC-1 clock resets, FFmpeg's Matroska muxer stores video
decode timestamps. The comparison checks those timestamps, packet durations,
and payloads. The playlist log and receipt record the adjustment and which
timestamp fields were checked.

If probing or forward-wrap verification fails on a supported two-clip MPEG-2
playlist, extraction can retry after filtering transport padding into a
temporary file. The retry keeps the opening non-keyframe packets and checks
every audio and video payload in order against the filtered disc stream. For
this Matroska output it compares the stored presentation timestamps and
records the source clip boundary and packet counts in the receipt. The
temporary file needs space alongside the MKV during extraction.
Multiple angles, interactive or timed stills, secondary streams, and
unsupported codecs are reported for investigation. Interactive graphics and
Blu-ray Java navigation are listed in the manifest. Blu-ray menu preservation
is not yet implemented. Verification checks metadata, timestamps, and
checksums. It does not compare every output packet with the source or perform
a full decode.

### Disc names in filenames

New DVD titles and menus, and Blu-ray playlists, use the source folder or ISO filename as a
prefix, for example `home_alone_disc_1_title_001.mkv` or
`home_alone_disc_1_playlist_00001.mkv`. A DVD menu might be named
`home_alone_disc_1_vts_001_lu_001_pgc_001.mkv`. Names are lowercased, whitespace becomes
underscores, punctuation is removed, and repeated underscores are collapsed.
For `VIDEO_TS` or `BDMV` directories, the parent folder supplies the name.
Use `--name` to choose a different name on the first extraction:

```bash
dvd-extract --name "Home Alone Disc 1" /path/to/disc.iso /path/to/output
bluray-extract --name "Home Alone Disc 1" /path/to/disc.iso /path/to/output
```

The same option is available on the title and menu extractors. The chosen name is
stored in `titles/.disc-archive-naming.json` so verification and resumed runs
use the same names even if the source is moved. Existing archives using
unprefixed names keep those names; files are not renamed automatically. Existing
unprefixed menus also keep their names, even in an archive with prefixed titles.
Gallery names are unchanged. An override must match the archive's existing
naming choice. If normalization leaves no usable characters, supply `--name`.

## DVD-Video usage

Extract an already-readable DVD ISO:

```bash
dvd-extract "/path/to/disc.iso"
```

Or extract from a DVD directory:

```bash
dvd-extract "/path/to/dvd-directory"
```

To choose the output directory explicitly:

```bash
dvd-extract "/path/to/disc.iso" "/path/to/output"
```

`dvd-extract` extracts all authored DVD titles and playable menu content to Matroska (`.mkv`) files. DVD LPCM audio is converted losslessly to Matroska-compatible PCM. All other streams are copied.

In a terminal, source fingerprinting shows byte progress and title and menu
extraction show live FFmpeg diagnostics and a progress meter. Menu durations
are not always known, so their meter shows elapsed media time. Each item's
commands and diagnostics, including retries, are saved under `OUTPUT/logs`.
When output is redirected, concise status lines replace the live display.

After extraction, the output is verified with `ffprobe` and a `manifest.json` file is created describing the extracted files. Later verification runs preserve that original and write a new `verified-YYYY-MM-DD-HHMMSS-UTC.json` file in the output directory, with a numeric suffix if needed. The command prints the result path, including for failed checks.

An interrupted extraction can be run again. Files are skipped only when a completion receipt matches the DVD source fingerprint and output SHA-256 checksum, and a fresh source comparison passes. Missing, changed, or unreceipted files are extracted again. Each extraction writes a temporary file and publishes the final MKV only after FFmpeg succeeds, the result can be probed, and its media matches the DVD source. Title checks also compare the MKV runtime and chapter count against the authored DVD metadata. A single-chapter title may use the whole MKV as its implicit chapter. When the whole-title read returns an incomplete multi-chapter MKV, extraction retries with bounded chapter reads and checks packet counts across the join. Existing archives without receipts must be re-extracted.

DVD title and menu verification rereads the source. It compares copied packet
contents, order, and presentation timing, and compares decoded PCM samples
normalized to 32 bits and their timing for DVD LPCM audio. When a whole-title source read
ends early, it checks the authored chapters individually. Comparison results
are stored in the receipt and manifest. A failed or unsupported comparison is
reported as unverified. If accessible source media matches the MKV but its
duration differs from the authored DVD metadata, the result is verified with
a warning showing the differing durations. The warning does not establish why
they differ. Source comparison adds disc reads and processing time.

If FFmpeg stops on a non-monotonic decode timestamp, extraction first retries
with the original timestamps while explicitly unwrapping exact cycles of the
DVD's 33-bit MPEG clock. The verifier records each wrap transition and requires
every packet payload and normalized timestamp to match the source. If that
targeted retry does not apply, extraction retries without `-xerror`. A retry is
rejected if FFmpeg reports other errors, and its output must still pass source
comparison before publication. Packet timestamp
differences above 1.1 ms and within the 3 ms comparison tolerance are recorded
in the source comparison and reported as warnings; smaller differences can arise
from Matroska timestamp rounding. Larger differences fail verification.

### Interactive still galleries

When a DVD title uses indefinite stills, `dvd-extract` prints the command to
export it and continues extracting the remaining titles and menus. Run the
printed `dvd-gallery-extract` command, then open the resulting `index.html`
in a browser. Keep the page, PNGs, and gallery manifest together. The page
holds each image until you use an available DVD chapter or menu control.
Links between gallery titles follow the disc. An exit to a DVD menu identifies
the destination on screen. Use the source DVD or ISO to play that menu.

Run `dvd-verify SOURCE OUTPUT` again after exporting. It checks the gallery
images and navigation against the source and reports unexported galleries as
pending. The exporter supports indefinite stills with chapter controls and
menu exits. It reports unsupported on-screen DVD buttons and other still
behavior rather than substituting a slideshow.

### Optional FLAC conversion after archiving

After verification, you can make a separate MKV with losslessly compressed FLAC
audio. Use a destination outside the verified archive so its checksums and
completion receipts remain valid.

```bash
input="/path/to/archive/titles/title_002.mkv"
/opt/ffmpeg-dvd/bin/ffprobe -v error -select_streams a \
  -show_entries stream=index,codec_name -of compact "$input"

# Example for a PCM track whose stream index is 1.
/opt/ffmpeg-dvd/bin/ffmpeg -n -i "$input" -map 0 -c copy -c:1 flac \
  "/path/to/converted/title_002.mkv"
```

Use the reported index for each `pcm_s16le` or `pcm_s24le` track you want to
convert. Add a separate `-c:<index> flac` for each selected track.

## Command and source map

The normal entry point is `dvd-extract`. It runs title extraction, menu
extraction, and verification in sequence, stopping if any step fails.

| Command | Purpose |
| --- | --- |
| `dvd-extract SOURCE [OUTPUT]` | Run the complete workflow; default output is `dvd-extract/`. |
| `dvd-title-extract SOURCE [OUTPUT]` | Extract authored titles only; default output is `titles/`. |
| `dvd-menu-extract SOURCE [OUTPUT]` | Extract playable menu content only; default output is `menus/`. |
| `dvd-gallery-extract SOURCE TITLE OUTPUT` | Export an interactive still gallery as an offline HTML page and lossless PNG images. |
| `dvd-verify SOURCE OUTPUT` | Recheck an extraction and write `manifest.json`; requires the original source. |
| `dvd-ifo-dump [--candidates] SOURCE` | Inspect DVD menu metadata; `--candidates` lists playable menu locations. |

When running the title and menu commands separately, use `OUTPUT/titles` and
`OUTPUT/menus` respectively so `dvd-verify SOURCE OUTPUT` can find them.
Use a separate output directory for each disc. Unexpected MKVs are reported,
not automatically deleted.

The code is organized as follows:

- `scripts/dvd-extract`: Bash orchestration for the complete workflow.
- `scripts/dvd-title-extract`, `scripts/dvd-menu-extract`, and `scripts/dvd-verify`:
  small Python entry points preserving the command names above.
- `scripts/dvd-archive`: shared Python implementation for source fingerprints,
  inventory discovery, extraction, completion receipts, and verification. It
  must be installed alongside the entry points; the Makefile handles this.
- `src/ifo_dump.c`: the libdvdread menu-inspection helper. `make` builds it as
  `build-ifo-dump`; installation names it `dvd-ifo-dump`.
- `tests/test_archive.py`: self-contained regression tests (`make test`).
- `tests/test-dvd-extract.py` and `tests/fixtures/`: checks against manifests
  from known DVD extractions (`make test-fixtures`).
- `vendor/`: the pinned FFmpeg source archive and authentication materials.
- `docs/DEPENDENCIES.md` and `docs/PROVENANCE.md`: dependency and source history.

From a checkout, build the helper with `make`, then use
`./scripts/dvd-extract SOURCE OUTPUT`. Installed commands require rebuilding
and reinstalling after source changes. FFmpeg and ffprobe are currently
expected under `/opt/ffmpeg-dvd/bin`.

## DVD-Video output

A DVD-Video extraction has this layout:

```text
output/
├── titles/
│   ├── disc_title_001.mkv
│   ├── disc_title_001.mkv.receipt.json
│   ├── disc_title_002.mkv
│   └── ...
├── menus/
│   ├── vts_001_lu_001_pgc_001.mkv
│   ├── vts_001_lu_001_pgc_001.mkv.receipt.json
│   └── ...
└── manifest.json
```

The `titles` directory contains authored DVD titles. The `menus` directory contains playable menu content identified from the DVD structure.

`manifest.json` (version 2) checks the expected title and menu inventory against the output, reports missing and unexpected files, and validates completion receipts and output checksums. Source discovery errors fail verification. It records the extracted files and verification results, including available stream, codec, chapter, duration, language, audio, and video information.

Completion receipts (`*.mkv.receipt.json`) must be kept alongside their MKVs. Fingerprinting reads the entire ISO or all `.IFO`, `.BUP`, and `.VOB` files in `VIDEO_TS`; source comparison reads the media again. Keep the source unchanged while commands run. The comparison checks the media packets that DVD navigation exposes and verifies decoded LPCM samples. DVD menu navigation and still-frame behavior remain represented by the original DVD source and the separate interactive gallery exports.

## Preservation notes

DVD-Video titles and playable menu content are remuxed without re-encoding. The original encoded audio and video streams are copied into Matroska containers whenever possible.

The current extraction does not reconstruct the original interactive DVD navigation. Menu video and audio are preserved as playable media, but DVD button behavior, navigation commands, and the original interactive menu experience are not reproduced by the resulting MKV files.

`disc-archive-tools` is intended to preserve the authored audiovisual content in accessible, inspectable files rather than emulate a DVD player.

## Testing

Run the regression test suite from the repository root:

```bash
make test
```

The self-contained tests exercise interrupted extraction, safe resume, discovery failures, source identity, and missing or altered outputs without DVD sources.

Check existing extraction manifests against the DVD regression fixtures separately:

```bash
make test-fixtures
```

The fixture checks cover expected titles, menu content, streams, chapters, and durations. They expect `test_dvd_extract/manifest.json` and `test_seinfeld_extract/manifest.json` from prior extractions; they do not run extraction themselves.

Producing those extraction manifests requires access to the corresponding test DVD sources; the repository does not contain copyrighted audiovisual content.

## Legal and licensing

`disc-archive-tools` is intended for lawful archival and preservation uses. Users are responsible for complying with applicable copyright law and the terms governing the media they process. Possession of a disc does not necessarily grant the right to reproduce or distribute its contents.

The current DVD-Video workflow does not provide copy-protection removal or decryption. It operates on already-readable DVD sources.

The software in this repository is licensed under the GNU General Public License version 2 or later (`GPL-2.0-or-later`). See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md) for details.

Third-party software retains its own copyright and licensing terms. See [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md) for dependency and licensing information.

Development history, source provenance, and the use of OpenAI ChatGPT during development are documented in [docs/PROVENANCE.md](docs/PROVENANCE.md).

# Roadmap

DVD-Video reliability and Blu-ray development can proceed in parallel. Each
track has its own completion criteria. Coordinate changes that affect both
tracks, especially receipt and manifest behavior.

## Operations Documentation and Operational Independence — owner validation pending

The [operations manual](docs/ops/README.md) covers installation, day-to-day
use, verification and restore, troubleshooting, and software maintenance. The
[validation record](docs/ops/MAINTENANCE.md#validation-record) documents the
staged Debian 12 audit and the checks still required on a fresh installation
and on representative media. Review those results before closing this milestone.

### Operational definition of done

For every future feature, review and record each item before marking it done.
Record when an item does not apply to the change.

- [ ] Document installation and dependency changes.
- [ ] Document configuration and defaults.
- [ ] Provide exact operator commands.
- [ ] Explain expected outputs and exit behavior.
- [ ] Define verification guarantees and limitations.
- [ ] Document known failure modes and the evidence used to diagnose them.
- [ ] Explain recovery and safe resumption.
- [ ] Complete regression checks and record the results.
- [ ] Review maintenance and compatibility implications.
- [ ] Update the README links or summary and the roadmap status as applicable.

### Operational follow-ups

- **Toolchain provenance.** Record the project revision, FFmpeg build identity
  and options, and dependency versions with new archives. Define how readers
  handle archives created before those fields exist.
- **Evidence-preserving rechecks.** Add a mode that writes a report to a
  separate location and preserves existing receipts and manifests byte for
  byte. Cover successful, failed, and legacy rechecks.
- **Alternate FFmpeg installations.** Support selecting and checking a
  matched FFmpeg and FFprobe pair so an alternate build can be tested without
  replacing the active default installation.
- **Archive-wide concurrency and recovery.** Evaluate locking across naming,
  extraction, gallery publication, and recheck. Define recovery across the
  MKV-to-receipt publication window and identify abandoned temporary files
  safely after abrupt interruption.
- **Fresh-system and media validation.** Complete the
  [owner-side checks](docs/ops/MAINTENANCE.md#owner-side-acceptance-checks),
  including both DVD metadata fixtures, a real Blu-ray comparison, and a
  restore on the intended archive filesystem. Record which sources, media
  behaviors, and platforms passed.

## Disc filenames — implemented

DVD titles and Blu-ray playlists use a normalized source-name prefix, with a
manual override and compatibility for existing unprefixed archives.

## DVD-Video reliability

### Archive rechecks — complete

Five existing archives were rechecked against their recorded sources: Frasier
season 1 disc 1, Massive Asses 3, Asa Akira Is Pure discs 1 and 2, and Squirt
Queens 11. All passed the current inventory, receipt, checksum, and media-probe
checks. The original manifests were preserved and timestamped results saved.
Passing these checks does not establish full content preservation or playback.

An Elegant Angel DVD, *Jada Fire Is Squirtwoman 4*, exposed complete 33-bit
MPEG timestamp-counter cycles at several chapter boundaries. FFmpeg's general
discontinuity handling eventually shifted audio by about 82 ms, while reading
chapters separately omitted 2 video and 11 audio packets. A targeted clock
unwrap preserved all 7,276 video and 7,574 audio packets and matched normalized
source timestamps within Matroska rounding. DVD extraction now tries that
correction before its general timestamp retry and records the detected wraps.

### Workflow visibility — implemented

DVD title and menu extraction display live FFmpeg diagnostics and progress in
a terminal, and save per-item logs including retries. Source fingerprinting
shows byte progress; redirected output uses concise status lines.

### Interactive still gallery export — implemented

Asa Akira Is Pure Disc 2 titles 7–17 use DVD navigation instructions to
hold still frames indefinitely. `dvd-extract` now identifies these titles,
prints the `dvd-gallery-extract` commands, and continues with the ordinary
titles and menus. The offline browser exports preserve the stills, chapter
navigation, and cross-title jumps. Exits to DVD menus identify their
destination on screen.

All 11 galleries passed source-based verification in staging. Their Next
and Previous paths matched continuous DVD navigation, and an offline
browser test confirmed that a still waits for input. The full staging
archive verified all 71 entries. The original ISO and archive were untouched.

Possible follow-up work includes supporting timed stills and on-screen DVD
buttons, and testing those behaviors on discs authored differently. A
desktop-player comparison is still open because mpv skipped the source
disc's holds during testing.

## SlutTV ISO playback — planned

### DVD-Video prototype

SlutTV will manage library metadata and serve the original readable ISO over
HTTP range requests. The embedded player will use libdvdnav to run the
disc's authored DVD menus. Touch and mouse will activate buttons directly
on the menu artwork, and arrow keys and Enter will follow the disc's authored
navigation. The first milestone is to verify menu video and audio, synchronized
button highlights, Play, and chapter selection on iPhone Safari and a desktop
browser.

### Client-side decoding and deinterlacing

Playback will keep the original ISO and encoded streams intact, with no
server-side transcoding or client-side re-encoding. Use browser-native decoding
where supported and evaluate FFmpeg in WebAssembly for streams that need
software decoding. Run FFmpeg's `bwdif` filter on decoded interlaced frames
before rendering when the device can sustain it. Verify playback and
deinterlacing performance on real devices before expanding support to additional
phones, TVs, and browsers.

### Blu-ray navigation

After the DVD milestone, prototype HDMV menus and pop-up navigation with
libbluray. Investigate BD-J separately because it requires a compatible Java
runtime.

## Blu-ray — next format

### Playlist extraction — in progress

The Blu-ray commands inventory authored playlists with libbluray, extract
supported streams with FFmpeg, and verify source fingerprints, chapters,
runtime, streams, checksums, and packet timestamps. The manifest identifies
interactive graphics and BD-J titles. Menu preservation remains open.

Initial staging runs on Its A Mommy Thing 5 and Breakin Em In 9 found
playlist-boundary problems. Several audio streams contain distinct packets
with identical DTS values at a clip transition. On Its A Mommy Thing 5
playlist 00001, the corresponding source packets have different timestamps.
The extractor now retries a supported two-clip timestamp-wrap layout using the
authored clip timing, then compares every video and audio packet's payload and
mapped timestamps with the source. Playlist 00001 passed this check in staging.

FFmpeg also failed to read some VC-1 dimensions or audio parameters, and
reported corrupt packets on another playlist. A larger probe lets some files
proceed, but it does not resolve all failures. These outputs need further
investigation before the workflow can be considered complete for these discs.

### Playlist triage — implemented

`bluray-diagnose` uses libbluray's effective playlist metadata and flags
possible duplicates, loops, short items, and overlaps for review.
`bluray-extract`, `bluray-title-extract`, and `bluray-verify` accept explicit
playlist selections. On *Smokey and the Bandit*, review flagged looping
playlists 00000 and 00013 and showed 00801 as a possible duplicate of the
feature with fewer chapters. A staged recheck verified 00800 by itself.
Regression coverage includes identical unreadable primary MPLS files with
divergent readable backups.

Investigate discs with a readable authored inventory that FFmpeg's
`bluray:` reader rejects with `0 usable playlists`. A synthetic short-only
source reproduced the open failure in the operations audit. The pinned reader
requires at least one relevant playlist of three minutes or more before it
selects the requested playlist. Record real disc examples before changing the
reader or offering an alternate extraction path.

### Packet diagnosis — next milestone

- **Packet diagnosis.** Anchor each authored clip occurrence by byte or packet
  position so repeated clips and clock resets remain distinguishable. Verify
  coverage of the authored clips and expected streams before calling a probe
  complete. Use ordered packet evidence per PID to tie a symptom to the
  affected clip occurrence. Mark incomplete or ambiguous comparisons as
  unresolved.
- **Regression coverage.** Test repeated clips with clock resets and truncated
  reads. Test a disc containing only short titles and report rejection by the
  pinned FFmpeg build's 180-second title filter as a reader limitation.

Real-disc packet diagnosis is pending. Review one conventional readable disc with a
multi-clip playlist and one documented failing disc. Record playlist decisions
and reasons, including which meaningful extras or alternate cuts to retain.
For a meaningful failing playlist, record the exact extraction command and
packet evidence at the affected clip boundary.

### Elegant Angel discs — observations

Tests of *Curvy Girls 3* and *Asa Akira Is Insatiable*, identified as Elegant
Angel releases, showed strikingly similar playlist structures and failures:

- Playlist 00007 repeats clip 00009 seven times. Both extractions reported
  a repeated audio DTS at 60.001 seconds.
- Playlists 00009 and 00010 failed their timestamp-correction retries on a
  backwards video DTS.
- The long playlist 00012, likely the feature on each disc, failed its retry
  when FFmpeg could not determine video dimensions and audio sample rate.
  FFmpeg also reported corrupt packets while reading it.
- Playlist 00000 stopped on a packet FFmpeg flagged as corrupt.

A follow-up on *Curvy Girls 3* playlist 00012 located a backward video
clock reset at the final one-second clip. The extractor can now map
that reset to the authored timeline using the source packet position.
The staged MKV preserved all 234,705 video and 305,880 audio packet
payloads and passed the stored timestamp and chapter checks.
The two clips have different VC-1 decoder configuration data. A strict
FFmpeg decode reports a corrupt frame when crossing the join in both a
raw joined sample and the corrected MKV, while the clips decode
separately. Handling that playback transition remains open.

Five other playlists on *Curvy Girls 3* (00003–00006 and 00008) failed
while probing because libbluray supplied long stretches of transport
padding before the authored streams. The MPEG-2 retry now removes
padding, preserves the opening packets, and checks the stored
presentation timestamps and the source packet sequence. All five
passed selected extraction and verification in staging.
The same retry also recovered 00001 and 00002 after their initial
forward-wrap remuxes failed packet verification. On 00000, the reader
exposes only the first 535 bytes of an otherwise readable 768-byte
audio packet. That failure remains open.

The shared patterns may reflect a common studio authoring workflow or template;
that is a hypothesis, not an established cause. They do not establish whether
the source data is damaged, the disc authoring is unusual, or our reading and
correction paths are at fault. Compare direct clip reads with playlist reads,
and test conventional Blu-rays as a baseline before drawing conclusions.
The original test logs and manifests identify the individual failures.

*Asa Akira Is Insatiable 2* shows the same patterns under different playlist
numbers. Playlist 00005 repeats clip 00004 seven times and fails on the same
60.001-second audio DTS. The likely feature is playlist 00001, about 3 hours
40 minutes; its retry also lacks video dimensions and audio sample rate.
Playlists 00003, 00004, and 00012 fail their timestamp retries on backwards
video DTS. Playlist numbers and clip IDs therefore cannot identify these
patterns reliably across releases.

Use the validated diagnostic evidence to choose the first extraction fix.
Re-extract the affected playlist and verify video and audio continuity.
Broader work includes lossless boundary handling for other playlist layouts
and dynamic stream changes. Test alternate angles, branching, additional
codecs, and a representative ISO before claiming support. Blu-ray menu
extraction and interactive navigation remain follow-up work.

### Linked Matroska segments — planned

Add an opt-in recovery path for playlists whose clips require different
decoder settings. Keep each clip's original packets and decoder settings in
its own segment inside one MKV. Use ordered chapters to join the authored
clip ranges on the playlist timeline.

Record each segment's byte range and corresponding source clip range in
the receipt. Teach the verifier to check every segment's packet payloads,
order, and stored timestamps against the source. Verify that the ordered
chapters reference all required segments and reproduce the authored timing.
Fail verification if a segment is missing, altered, or referenced incorrectly.

Use *Curvy Girls 3* playlist 00000 as the first real-disc test. The staged
prototype preserved 599 video packets and 750 audio packets, and mpv
reopened the VC-1 decoder at the switch and decoded all 599 video frames.
The bundled FFprobe saw only the first segment. Test that the archive
verifier covers both segments, and document that playback of the full
playlist requires a player that supports ordered chapters and linked segments.

## Format backlog

Audio CD, Video CD (VCD), Super Video CD (SVCD), and DVD-Audio are planned.
Their order is open.

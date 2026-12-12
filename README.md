# disc-archive-tools

Free and open-source tools for extracting and preserving optical-media content
in inspectable formats. The current tools work with already-readable DVD-Video
and Blu-ray ISO images or disc directories. Keep the readable source alongside
its extracted media and verification evidence.

## Quick start

Build and check the tools on Debian 12 using the [installation manual](docs/ops/INSTALLATION.md).
Then choose a fresh output root for each disc.

```bash
dvd-extract "/path/to/readable-dvd.iso" "/path/to/dvd-archive"
bluray-diagnose "/path/to/readable-bluray.iso"
bluray-extract --playlist 00800 "/path/to/readable-bluray.iso" "/path/to/bluray-archive"
```

Use a playlist number reported by diagnosis. Read the verification result path
printed by the extraction workflow and check its exit status. The [operations
manual](docs/ops/README.md) covers all installed commands, menus and galleries,
playlist selection, rechecks, backup and restore, and maintenance. Start with
[Verification](docs/ops/VERIFICATION.md) to interpret what was preserved.

## Format support

- DVD-Video title and playable menu extraction, source comparison, and export
  of supported interactive still galleries.
- Blu-ray playlist extraction and verification for supported streams and
  layouts. Authored Blu-ray menus and BD-J navigation remain in the source.
- Experimental [browser byte-range probe](prototypes/dvd-browser/README.md)
  for a readable DVD ISO. See the [roadmap](ROADMAP.md) for SlutTV playback
  milestones and planned support for Audio CD, VCD, SVCD, and DVD-Audio.

## Legal and licensing

`disc-archive-tools` is intended for lawful archival and preservation uses. Users are responsible for complying with applicable copyright law and the terms governing the media they process. Possession of a disc does not necessarily grant the right to reproduce or distribute its contents.

The current DVD-Video workflow does not provide copy-protection removal or decryption. It operates on already-readable DVD sources.

The software in this repository is licensed under the GNU General Public License version 2 or later (`GPL-2.0-or-later`). See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md) for details.

Third-party software retains its own copyright and licensing terms. See [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md) for dependency and licensing information.

Development history, source provenance, and the use of OpenAI ChatGPT during development are documented in [docs/PROVENANCE.md](docs/PROVENANCE.md).

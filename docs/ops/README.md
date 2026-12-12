# Operations manual

- [Installation](INSTALLATION.md) covers Debian 12, authenticating and building FFmpeg, installation paths, and installation checks.
- [Operations](OPERATIONS.md) covers DVD and Blu-ray workflows, commands, output layout, and resumption.
- [Verification](VERIFICATION.md) explains the checks and their limits, how to read the evidence, and how to back up and restore an archive.
- [Troubleshooting](TROUBLESHOOTING.md) starts from symptoms and identifies the evidence to save before retrying.
- [Maintenance](MAINTENANCE.md) covers regression tests, upgrades, rollback, and recording the software used to create an archive.

Keep the readable source and the complete archive together, with an independent
inventory and checksum record. The source is the preservation copy of authored
navigation. The extracted media, inventory, receipts, and logs explain what the
tools could preserve from it.

The [dependency inventory](../DEPENDENCIES.md), [source provenance](../PROVENANCE.md),
and [vendored FFmpeg records](../../vendor/README.md) describe the software inputs.
The [maintenance validation record](MAINTENANCE.md#validation-record) distinguishes
tested procedures from checks that still need a source disc or another machine.
The [browser connection prototype](../../prototypes/dvd-browser/README.md) is
experimental. See the [roadmap](../../ROADMAP.md) for planned capabilities.

# Changelog

## 0.7.2

- Resolve queued scans by the registered Bluetooth radio's hardware address when Linux changes its controller number.

## 0.7.1

- Retry BLE discovery on the selected radio when BlueZ tries a Classic profile or times out.
- Let administrators reset one receiver's Bluetooth entry from discovery while retaining its inventory and scan history.

## 0.7.0

- Added administrator controls for rebooting the Pi and applying GitHub updates.
- Distinguished onboard Bluetooth from external USB radios in discovery.
- Added scanner deletion from Edit profile while preserving diagnostic history.
- Added exFAT drive detection, scanner search, and view-specific browser polling.
- Updated Bluetooth, photo, and PDF dependencies.

## Phase 1 testing milestone

- Replaced shared-key browser sign-in with named Administrator and User accounts and mandatory first-login password changes.

- Documented the existing application, reusable diagnostics and roadmap.
- Added persistent vehicle dossiers, ownership periods, plate and VIN search, notes and documentation visits.
- Added protected bulk photo and document upload, HEIC/JPEG/PNG previews, metadata and location provenance, comparisons, attribution and revision history.
- Added named staff accounts, basic roles, configurable private storage and TLS, and verified backup/restore tooling.

## Phase 2

- Added a scanner registry with permanent IDs, profiles and printable QR codes.
- Added verified assignments, administrator confirmation of conflicts and a dated assignment history.
- Added persistent scan jobs, diagnostic snapshot links and coverage-aware comparisons.

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-07

### Added

- Added `--port` to configure the OSC destination UDP port, which defaults to `8000`.
- Added `--lost-track-grace SECONDS` to configure how long the tracker waits before sending `/object/deleted` for a missing track. The default is `0.5` seconds. Set it to `0` to send the event on the first frame where the track is missing.
- Added `osc-test-client` to simulate an object moving in a square and send OSC events.

### Changed

- Excluded people from tracking by default. Pass `--include-people` to track them alongside other objects.
- Switched from Poetry to uv for dependency management and Hatchling for packaging.

## [0.1.0] - 2024-12-09

- Release to an unsuspecting world

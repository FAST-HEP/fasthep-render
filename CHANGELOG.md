# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project uses
calendar versioning (`YYYY.MM.N`) rather than semantic versioning.

Release sections are generated from the commit messages (`git-cliff`, rules in
[FAST-HEP/.github](https://github.com/FAST-HEP/.github/blob/main/docs/commit-convention.md)) when a
release is prepared. Do not edit them by hand, and do not add entries under `## [Unreleased]`: it
stays empty.

## [Unreleased]

## [2026.12.2] - 2026-12-16

### Added

- **Breaking**: **graph**: Bind fasthep.render.graph_d2 as a flow Hook (2026-12-15)
- **Breaking**: **hist**: Infer histogram render axes in a compile.node hook (2026-12-15)

### Fixed

- **hist**: Always render with the non-interactive Agg backend (2026-12-16)

## [2026.12.1] - 2026-12-11

### Changed

- **Breaking**: **reports**: Stop setting the artifact format on results (2026-11-26)

### Fixed

- **reports**: Report the files written as absolute paths (2026-11-25)
- **sinks**: Report one result per file a heatmap writes and none for a skipped render (2026-11-25)

## [2026.11.1] - 2026-11-02

### Added

- The `fasthep.render.graph_d2` compile hook skips graphs larger than `max_d2_bytes` (hook parameter,
  default 50 kB; typical graphs are below 10 kB) with a warning that names the command to render them (`fasthep render graph
  <build dir>`); rendering a large graph took minutes of every compile. `render_compile_graph` renders
  the graph of a compile output directory regardless of size.

## [2026.10.1] - 2026-10-26

### Added

- Allowed `hist1d` plots to have optional data (no data overlay required).

## [2026.08.1] - 2026-08-19

### Added

- Added a D2-based graph renderer and compile hook for rendering compiled graphs as diagrams.
- Added a schema comparison report, built on general input products.
- Added support for Flow's variation syntax in render operations.
- Added an area-normalisation option to comparison plots.

### Changed

- Moved the render model, types, and registry from `fasthep-flow` into `fasthep-render`.
- Improved the provenance report template.
- Render operations now skip inactive inputs instead of processing them.
- Reorganised the internal module layout for easier navigation.
- Renamed "author" terminology to "workflow" throughout, aligning with the published talk and
  paper.

### Fixed

- D2 compile graphs now render as SVG by default, giving better text boundaries.

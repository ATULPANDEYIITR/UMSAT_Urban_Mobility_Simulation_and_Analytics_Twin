# Changelog

All notable changes to UMSAT are recorded here.

## [1.0.0] - 2026-12-22

### Added

- Directed road network models with input validation and road-closure support.
- Congestion-aware shortest-travel-time routing and deterministic time-step simulation.
- Trip outcomes and network analytics for speed, distance, completion, and estimated delay.
- Explicit route-assignment and time-step workload limits for synchronous API requests.
- FastAPI health, metadata, and scenario simulation endpoints with OpenAPI documentation.
- Scenario example, unit/API test suite, package metadata, and environment template.
- GitHub Actions CI, Dependabot configuration, and a non-root Docker image.
- Setup, operation, API, deployment, and model-assumption documentation.

### Notes

- This is a mesoscopic planning model. City-specific calibration and operational deployment controls remain required before production decision use.

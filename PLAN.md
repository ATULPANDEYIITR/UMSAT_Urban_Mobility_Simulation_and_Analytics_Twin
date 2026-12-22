# UMSAT implementation plan

## Purpose

Build a reproducible urban mobility simulation and analytics service around directed road networks, trip demand, congestion-aware routing, discrete-time movement, and interpretable network metrics. The product remains a planning-grade model until calibrated with city-specific observations.

## Definition of done

- [x] Validate network entities, IDs, references, numeric ranges, time-step workload, and route-assignment workload.
- [x] Represent directed road segments, road closures, capacities, speeds, and trip demand.
- [x] Assign deterministic shortest-travel-time routes using departure-time network occupancy.
- [x] Simulate vehicle-group movement in configurable time steps.
- [x] Report completed, in-progress, and unreachable trips.
- [x] Report trip- and network-level performance metrics.
- [x] Expose health, metadata, and simulation endpoints through FastAPI.
- [x] Add unit and API tests for core paths, validation, and failure cases.
- [x] Add Python package metadata, environment example, and dependency declarations.
- [x] Add CI, dependency update configuration, and a non-root Docker image.
- [x] Document setup, API usage, model assumptions, configuration, deployment, and troubleshooting.
- [x] Run the repository's GitHub Actions workflow and inspect its completed result on Python 3.11, 3.12, and 3.13.
- [x] Verify a fresh GitHub Actions checkout, dependency installation, lint, and tests; build a wheel and smoke-test the documented API locally. A separate local git clone was blocked by outbound DNS.
- [ ] Calibrate the model against a city-specific dataset and independently validate its predictions.
- [ ] Deploy to an approved hosting environment with authentication, TLS, rate limits, and monitoring.

## Milestones

1. **Core model**: validated entities, directed graph, routing, congestion, simulation loop, and analytics.
2. **Service interface**: FastAPI endpoints, OpenAPI schema, bounded request workload, and environment configuration.
3. **Quality and delivery**: tests, linting, multi-version CI, dependency automation, and Docker image.
4. **Documentation and operations**: README, changelog, progress log, deployment guidance, security boundaries, and troubleshooting.
5. **Operational validation**: clean network-enabled verification, model calibration, and approved deployment.

## Key design decisions

- Use a deterministic mesoscopic model with a BPR-style speed adjustment instead of claiming microscopic vehicle behavior.
- Keep the domain engine independent from the HTTP framework and persistent storage.
- Treat each road as directed. Reverse travel requires a separate reverse segment.
- Interpret segment capacity as an effective whole-segment hourly capacity; the lane count is metadata.
- Route each trip at departure based on the current step's estimated occupancy; movement is advanced in discrete time steps.
- Keep the API stateless. No database, external data service, paid dependency, or credential is required by the current scope.
- Bound input sizes, total step/trip work, and trip/road route-assignment work because simulation runs synchronously in the API process.

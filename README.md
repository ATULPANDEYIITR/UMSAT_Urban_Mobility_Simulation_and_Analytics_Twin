# UMSAT: Urban Mobility Simulation and Analytics Twin

UMSAT is a deterministic, API-driven urban mobility planning simulator. It models a directed road network, assigns trips to congestion-aware routes, advances vehicles in discrete time steps, and returns trip-level outcomes and network performance metrics.

The current engine is a **mesoscopic planning model**, not a calibrated microscopic traffic simulator. It uses a BPR-style volume-to-capacity relationship to estimate congestion. Results are suitable for software demonstrations, scenario comparison, and early planning workflows. They must not be treated as calibrated forecasts or operational traffic-control instructions without validation against local traffic counts and observed travel times.

## Features

- Directed road networks with nodes, road segments, lane metadata, speed limits, capacities, and road closures.
- Deterministic shortest-travel-time route assignment at each trip's departure time.
- Congestion-aware speeds using a BPR-style volume/capacity function.
- Discrete-time vehicle movement, including trips that remain in progress at the end of the scenario.
- Trip status reporting for completed, in-progress, and unreachable trips.
- Network timeline metrics: active and completed vehicles, unreachable trips, step-average speed, and distance travelled.
- Aggregate metrics: completion rate, distance, vehicle travel time, average speed, and estimated delay.
- Validated JSON input, bounded scenario size, health endpoint, and interactive OpenAPI documentation.
- Reproducible tests, GitHub Actions CI, Dependabot configuration, and a non-root Docker image.

## Requirements

- Python 3.11 or newer.
- pip.
- Docker is optional for container execution.

## Setup

Create and activate a virtual environment, then install the application and development tools:

\`\`\`bash
python -m venv .venv
\`\`\`

Windows PowerShell:

\`\`\`powershell
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
\`\`\`

Linux or macOS:

\`\`\`bash
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
\`\`\`

Alternatively, install runtime dependencies only with \`python -m pip install -r requirements.txt\`. Install \`requirements-dev.txt\` when using a requirements-file workflow.

## Run the API

Copy \`.env.example\` to \`.env\` and adjust values as required. The application reads environment variables directly; it does not load \`.env\` automatically. In PowerShell:

\`\`\`powershell
$env:UMSAT_HOST = "127.0.0.1"
$env:UMSAT_PORT = "8000"
$env:UMSAT_LOG_LEVEL = "info"
python main.py
\`\`\`

Linux or macOS:

\`\`\`bash
export UMSAT_HOST=127.0.0.1
export UMSAT_PORT=8000
export UMSAT_LOG_LEVEL=info
python main.py
\`\`\`

The service listens on \`http://127.0.0.1:8000\` by default. Visit \`http://127.0.0.1:8000/docs\` for the interactive API, or \`http://127.0.0.1:8000/health\` for the health check.

## Run a scenario

A complete example is available at \`examples/basic_scenario.json\`. With the service running:

\`\`\`bash
curl.exe -X POST "http://127.0.0.1:8000/api/v1/simulations" -H "Content-Type: application/json" --data-binary "@examples/basic_scenario.json"
\`\`\`

The endpoint accepts a \`SimulationScenario\` JSON object with:

| Field | Meaning |
|---|---|
| \`name\` | Scenario name. |
| \`nodes\` | Unique node IDs; optional latitude/longitude must be supplied together. |
| \`roads\` | Directed segments with source, target, length, free-flow speed, hourly capacity, lane count, and enabled state. |
| \`trips\` | Unique trip IDs, origin, destination, departure minute, and represented vehicle count. |
| \`duration_minutes\` | Simulation horizon, from 1 to 10,080 minutes. |
| \`time_step_minutes\` | Step size, from 1 to 60 minutes. |

Road capacities should represent the effective capacity for the whole segment in vehicles per hour. \`lanes\` is retained as network metadata and is not multiplied into the capacity automatically. Each road is directional; add a reverse segment when travel is permitted in both directions.

### Response interpretation

Each trip is returned as \`completed\`, \`in_progress\`, or \`unreachable\`. \`distance_km\` and \`actual_travel_minutes\` on a trip are per represented trip group, while aggregate distance and time metrics are vehicle-weighted using \`vehicle_count\`. Trips that have not completed by the simulation horizon are not included in completed-trip average travel time or delay. The completion rate is trip-weighted.

The route for each trip is selected at departure using the congestion estimate at that time. Vehicle movement and network occupancy are then updated at each time step. A trip that cannot reach its destination on enabled directed roads is reported as unreachable rather than causing the whole scenario to fail.

## API

| Method | Path | Description |
|---|---|---|
| \`GET\` | \`/\` | Service metadata and useful paths. |
| \`GET\` | \`/health\` | Liveness/health response. |
| \`POST\` | \`/api/v1/simulations\` | Validate and run one scenario. |
| \`GET\` | \`/docs\` | Interactive Swagger documentation. |
| \`GET\` | \`/openapi.json\` | OpenAPI schema. |

Invalid payloads return HTTP 422 with validation details. The API is stateless: scenarios and results are not persisted.

## Configuration

| Variable | Default | Description |
|---|---|---|
| \`UMSAT_HOST\` | \`127.0.0.1\` | Bind address. Use \`0.0.0.0\` inside a container. |
| \`UMSAT_PORT\` | \`8000\` | TCP port, from 1 to 65,535. |
| \`UMSAT_LOG_LEVEL\` | \`info\` | Uvicorn log level: \`critical\`, \`error\`, \`warning\`, \`info\`, \`debug\`, or \`trace\`. |

Scenario limits protect the synchronous API from oversized requests: at most 2,000 nodes, 10,000 roads, and 10,000 trips; no more than 250,000 time-step/trip work units; and no more than 10,000,000 trip/road route-assignment work units. Reduce trips, duration, time steps, or road segments when a limit is exceeded.

## Architecture

\`\`\`text
HTTP client / Swagger
        |
        v
FastAPI API (src/umsat/api.py)
        |
        v
Pydantic validation (src/umsat/models.py)
        |
        v
Simulation engine (src/umsat/engine.py)
        |
        +--> Directed adjacency graph and Dijkstra route assignment
        +--> BPR-style congestion and time-step vehicle movement
        +--> Trip outcomes and aggregate/timeline analytics
\`\`\`

The engine has no database or external-service dependency. It is deterministic for the same validated scenario and software version. The API layer can be replaced or extended without changing the simulation model.

## Tests and quality checks

\`\`\`bash
python -m pip install -e ".[dev]"
ruff check .
pytest
\`\`\`

GitHub Actions runs linting and tests on Python 3.11, 3.12, and 3.13 for pushes to \`main\` and pull requests targeting \`main\`. Dependabot checks Python and GitHub Actions dependencies monthly.

## Docker

Build and run the container:

\`\`\`bash
docker build -t umsat:local .
docker run --rm -p 8000:8000 umsat:local
\`\`\`

The image uses Python 3.13 slim, installs only runtime dependencies, runs as a non-root user, and defines a health check. The container binds to \`0.0.0.0:8000\`; the published port remains controlled by Docker.

## Deployment and security

No cloud provider, production credentials, or deployment target is configured in this repository. The Docker image is the portable deployment artifact. For internet-facing use, deploy behind a TLS-terminating reverse proxy or managed ingress, add authentication and rate limiting at that boundary, restrict request sizes and concurrency, and configure logs/monitoring. Do not expose the unauthenticated simulation endpoint directly to an untrusted public network.

The application does not read secrets or require API keys. Keep real \`.env\` files out of version control. The current model is not calibrated to any specific city; validate capacities, free-flow speeds, trip demand, and outputs against trusted local observations before operational use.

## Troubleshooting

- **\`ModuleNotFoundError: umsat\`**: activate the project virtual environment and run \`python -m pip install -e .\` from the repository root.
- **Port already in use**: set \`UMSAT_PORT\` to another available port.
- **HTTP 422**: check unique IDs, road/trip node references, directed connectivity, numeric ranges, departure times, and the scenario workload limit.
- **Trip is \`unreachable\`**: confirm that a directed path of enabled road segments connects its origin and destination. Add reverse roads when the network permits reverse travel.
- **Trip is \`in_progress\`**: increase \`duration_minutes\`, reduce congestion, or review segment lengths, speeds, and capacities.
- **Docker health check fails**: inspect container logs and verify that the application starts on port 8000.

## Project status

See [PLAN.md](PLAN.md), [PROGRESS.md](PROGRESS.md), and [CHANGELOG.md](CHANGELOG.md) for scope, completion status, decisions, and release notes.

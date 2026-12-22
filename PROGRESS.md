# UMSAT progress log

## Current status

The initial application implementation and documentation are present. Local unit and API tests pass in the available Python 3.13 environment. Repository changes are being applied through the connected GitHub API because the execution environment cannot resolve \`github.com\` for a normal clone or local Git push.

## Completed

- Verified repository metadata and \`main\` branch; connected account has repository admin and push permissions.
- Recorded starting commit: \`3bdb48d159c8ab73b5786d621529c383de0146dd\`.
- Created \`backup-before-agent\` branch at the exact starting commit as a recoverable backup.
- Inspected all repository files, full tree, available commit history, issues, pull requests, releases, and workflow directory. No open/closed issues, pull requests, releases, or workflow files were present at baseline.
- Baseline test: 1 existing placeholder test passed when run from a local snapshot.
- Implemented the directed-road simulation model, Pydantic validation, congestion-aware route assignment, time-stepped vehicle movement, analytics, FastAPI interface, example scenario, tests, CI, Dependabot, packaging, environment example, and Dockerfile.
- Expanded test suite: 14 tests passed locally.
- Python bytecode compilation passed.
- Installed the editable project locally with build isolation disabled; API health and OpenAPI endpoints returned HTTP 200.
- Added README, implementation plan, changelog, and this progress record.

## Decisions and constraints

- The GitHub connector exposes file/commit/tree/ref operations but not the Git tag-creation endpoint. The required \`backup-before-agent\` tag therefore could not be created; a backup branch was created instead.
- Direct \`git clone\` failed because this environment cannot resolve \`github.com\`. Repository reads and writes are performed using the authorized GitHub connector. A clean clone/build test cannot be claimed.
- The environment already contains FastAPI, Pydantic, Uvicorn, pytest, and httpx. Editable installation succeeded with \`--no-build-isolation\`; build isolation tried to reach PyPI and failed because outbound DNS is unavailable.
- Ruff is declared as a development dependency and in CI, but it is not installed in this isolated runtime; local Ruff execution could not be completed.
- No deployment provider or credentials exist in the repository. Docker deployment files are prepared, but no live service was created.
- No calibrated city dataset is included. The engine must be treated as a planning-grade demonstrator until independently calibrated.

## Pending

- Verify the new documentation and source commits on \`main\`.
- Inspect GitHub Actions workflow results after the workflow is triggered.
- Tag a release only if the connector exposes an appropriate tag operation and CI passes.
- Perform a clean clone and dependency installation in a network-enabled environment.
- Complete calibration and approved production deployment before treating outputs as operational forecasts.

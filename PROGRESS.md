# UMSAT progress log

## Current status

The implementation and operating documentation are committed to the default branch. Local unit/API tests, package wheel creation, and a live local HTTP smoke test pass in the available Python 3.13 environment. Remote CI identified a lint-only issue; a focused correction is being pushed and the new workflow run will be checked.

## Completed

- Verified repository metadata and \`main\` branch; connected account has repository admin and push permissions.
- Recorded starting commit: \`3bdb48d159c8ab73b5786d621529c383de0146dd\`.
- Created \`backup-before-agent\` branch at the exact starting commit as a recoverable backup.
- Inspected all repository files, full tree, available commit history, issues, pull requests, releases, and workflow directory. No issues, pull requests, releases, or workflow files were present at baseline.
- Baseline test: 1 existing placeholder test passed when run from a local snapshot.
- Implemented the directed-road simulation model, Pydantic validation, congestion-aware route assignment, time-stepped vehicle movement, analytics, FastAPI interface, example scenario, tests, CI, Dependabot, packaging, environment example, and Dockerfile.
- Expanded local suite: 14 tests passed.
- Python bytecode compilation passed.
- Built a local wheel successfully using the installed build backend with build isolation disabled.
- Installed the editable project locally with build isolation disabled; API health and OpenAPI endpoints returned HTTP 200.
- Started the API locally and posted the example scenario; the health endpoint and simulation endpoint both returned HTTP 200.
- Added README, implementation plan, changelog, and this progress record.
- Pushed feature commit \`745d021d85281611099f0a6e9de89e567d9a059d\` and documentation commit \`a9286a3eb9554e5ba532620a6fec6617c730c776\` to \`main\`.

## Decisions and constraints

- The GitHub connector exposes file/commit/tree/ref operations but not the Git tag-creation endpoint. The requested \`backup-before-agent\` tag could not be created; a backup branch was created instead.
- Direct \`git clone\` failed because this environment cannot resolve \`github.com\`. Repository reads and writes are performed using the authorized GitHub connector. A clean clone/build test cannot be claimed.
- The environment already contains FastAPI, Pydantic, Uvicorn, pytest, and httpx. Editable installation and wheel creation succeeded with \`--no-build-isolation\`; build isolation tried to reach PyPI and failed because outbound DNS is unavailable.
- Ruff was not installed in the isolated runtime. GitHub Actions installed Ruff and found three UP037 warnings in model return annotations. Those annotations are being corrected; local Ruff execution remains unavailable.
- The first remote CI run installed the package successfully. Python 3.11 and 3.12 jobs failed at lint, so their tests were skipped. The Python 3.13 job was still running at the time of this update.
- No deployment provider or credentials exist in the repository. Docker deployment files are prepared, but no live service was created.
- No calibrated city dataset is included. The engine must be treated as a planning-grade demonstrator until independently calibrated.

## Pending

- Verify the lint-fix commit and rerun CI on all supported Python versions.
- Inspect the CI job conclusions and logs.
- Tag a release only if the connector exposes an appropriate tag operation and CI passes.
- Perform a clean clone and dependency installation in a network-enabled environment.
- Complete calibration and approved production deployment before treating outputs as operational forecasts.

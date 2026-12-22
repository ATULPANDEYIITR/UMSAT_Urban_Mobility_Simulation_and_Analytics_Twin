# UMSAT progress log

## Current status

The implementation and documentation are committed to the default branch. Final CI run `51081740995` passed on Python 3.11, 3.12, and 3.13. The 15-test local suite, wheel creation, and live API smoke tests also pass. City-specific model calibration and hosted production deployment remain outside the verified scope.

## Completed

- Verified repository metadata and `main` branch; connected account has repository admin and push permissions.
- Recorded starting commit: `3bdb48d159c8ab73b5786d621529c383de0146dd`.
- Created `backup-before-agent` branch at the exact starting commit as a recoverable backup.
- Inspected all repository files, full tree, available commit history, issues, pull requests, releases, and workflow directory. No issues, pull requests, releases, or workflow files were present at baseline.
- Baseline test: 1 existing placeholder test passed when run from a local snapshot.
- Implemented the directed-road simulation model, Pydantic validation, congestion-aware route assignment, time-stepped vehicle movement, analytics, FastAPI interface, example scenario, tests, CI, Dependabot, packaging, environment example, and Dockerfile.
- Expanded local suite: 15 tests passed, including a regression test for route-assignment workload limits.
- Python bytecode compilation passed.
- Built a local wheel successfully using the installed build backend with build isolation disabled.
- Installed the editable project locally with build isolation disabled; API health and OpenAPI endpoints returned HTTP 200.
- Started the API locally and posted the example scenario; health and simulation endpoints both returned HTTP 200. All 3 example trips completed, representing 54 vehicles.
- GitHub Actions runs `51080622240`, `51081196865`, and final run `51081740995` passed all three matrix jobs (Python 3.11, 3.12, and 3.13), including fresh checkout, package installation, Ruff lint, and pytest.
- Corrected the three Ruff UP037 findings in commit `94b7808e453fd71174842bec166240b33ed31a05`; no checks were disabled or weakened.
- Added a separate trip-by-road route-assignment work ceiling and a regression test in commit `e703be0a0c94fac25c042f921ce5112457f028ed`; the 15-test local suite and remote CI run both pass.
- Confirmed the latest application commit on `main` is `e703be0a0c94fac25c042f921ce5112457f028ed` and the backup branch still points to the original commit.
- Added README, implementation plan, changelog, and this progress record.
- Pushed implementation commit `745d021d85281611099f0a6e9de89e567d9a059d`, documentation commit `a9286a3eb9554e5ba532620a6fec6617c730c776`, lint-fix commit `94b7808e453fd71174842bec166240b33ed31a05`, and route-workload hardening commit `e703be0a0c94fac25c042f921ce5112457f028ed` to `main`.
- Searched the working project files for common credential/private-key patterns; no matches were found.

## Decisions and constraints

- The GitHub connector exposes file/commit/tree/ref operations but not the Git tag-creation endpoint. The requested `backup-before-agent` tag and a release tag could not be created; the exact starting commit is preserved by the `backup-before-agent` branch instead.
- Direct `git clone` failed because this environment cannot resolve `github.com`. Repository reads and writes were performed using the authorized GitHub connector. GitHub Actions performed a fresh checkout and passed its install/lint/test matrix.
- The environment already contains FastAPI, Pydantic, Uvicorn, pytest, and httpx. Editable installation and wheel creation succeeded with `--no-build-isolation`; build isolation tried to reach PyPI and failed because outbound DNS is unavailable.
- Ruff was not initially installed in the isolated runtime. GitHub Actions installed Ruff, reported three UP037 annotation findings, and passed after those annotations were corrected.
- Dependabot opened PR #1 (setup-python 5 to 7) and PR #2 (checkout 4 to 7). Their recorded CI runs used the earlier commits that still contained the lint findings, so neither PR was merged. They remain open for a fresh review against the green default branch.
- Docker is not installed in this runtime, so the Docker image itself was not built locally. The Dockerfile is committed; its image build remains unverified.
- No deployment provider or credentials exist in the repository. Docker deployment files are prepared, but no live service was created.
- No calibrated city dataset is included. The engine must be treated as a planning-grade demonstrator until independently calibrated.

## Pending

- Review and rerun the two Dependabot action-major-version PRs against the current green default branch before merging either.
- Build and run the Docker image in a Docker-enabled environment.
- Create a backup tag and release tag once a tag-creation operation is available.
- Complete calibration against a city-specific dataset and approved production deployment with authentication, TLS, rate limits, and monitoring before treating outputs as operational forecasts.

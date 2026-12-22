"""HTTP API for the UMSAT simulation engine."""

from fastapi import FastAPI, HTTPException

from . import __version__
from .engine import SimulationEngine
from .models import SimulationResult, SimulationScenario

app = FastAPI(
    title="UMSAT Urban Mobility Simulation and Analytics Twin",
    description=(
        "A deterministic mesoscopic urban mobility simulator with directed-road "
        "routing, congestion-aware travel times, and network performance metrics."
    ),
    version=__version__,
)
_engine = SimulationEngine()


@app.get("/", tags=["service"])
def root() -> dict[str, str]:
    return {
        "service": "UMSAT Urban Mobility Simulation and Analytics Twin",
        "version": __version__,
        "health": "/health",
        "api": "/api/v1/simulations",
        "documentation": "/docs",
    }


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.post(
    "/api/v1/simulations",
    response_model=SimulationResult,
    tags=["simulations"],
    summary="Run an urban mobility scenario",
)
def create_simulation(scenario: SimulationScenario) -> SimulationResult:
    try:
        return _engine.run(scenario)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

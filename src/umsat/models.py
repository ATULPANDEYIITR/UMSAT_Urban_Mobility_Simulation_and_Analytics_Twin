"""Validated input and output models for UMSAT."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class MobilityNode(StrictModel):
    id: str = Field(min_length=1, max_length=64)
    name: str | None = Field(default=None, max_length=120)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def coordinates_are_paired(self) -> MobilityNode:
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be supplied together")
        return self


class RoadSegment(StrictModel):
    id: str = Field(min_length=1, max_length=64)
    source: str = Field(min_length=1, max_length=64)
    target: str = Field(min_length=1, max_length=64)
    length_km: float = Field(gt=0, le=500)
    free_flow_speed_kph: float = Field(gt=0, le=200)
    capacity_vehicles_per_hour: float = Field(gt=0, le=100_000)
    lanes: int = Field(default=1, ge=1, le=20)
    enabled: bool = True

    @model_validator(mode="after")
    def endpoints_must_differ(self) -> RoadSegment:
        if self.source == self.target:
            raise ValueError("road segment source and target must differ")
        return self


class MobilityTrip(StrictModel):
    id: str = Field(min_length=1, max_length=64)
    origin: str = Field(min_length=1, max_length=64)
    destination: str = Field(min_length=1, max_length=64)
    departure_minute: float = Field(ge=0)
    vehicle_count: int = Field(default=1, ge=1, le=1_000)


class SimulationScenario(StrictModel):
    name: str = Field(default="Urban mobility scenario", min_length=1, max_length=120)
    nodes: list[MobilityNode] = Field(min_length=2, max_length=2_000)
    roads: list[RoadSegment] = Field(min_length=1, max_length=10_000)
    trips: list[MobilityTrip] = Field(default_factory=list, max_length=10_000)
    duration_minutes: int = Field(default=120, ge=1, le=10_080)
    time_step_minutes: int = Field(default=5, ge=1, le=60)

    @model_validator(mode="after")
    def validate_network_and_workload(self) -> SimulationScenario:
        node_ids = [node.id for node in self.nodes]
        road_ids = [road.id for road in self.roads]
        trip_ids = [trip.id for trip in self.trips]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("node IDs must be unique")
        if len(road_ids) != len(set(road_ids)):
            raise ValueError("road IDs must be unique")
        if len(trip_ids) != len(set(trip_ids)):
            raise ValueError("trip IDs must be unique")

        known_nodes = set(node_ids)
        for road in self.roads:
            if road.source not in known_nodes or road.target not in known_nodes:
                raise ValueError(f"road '{road.id}' references an unknown node")
        for trip in self.trips:
            if trip.origin not in known_nodes or trip.destination not in known_nodes:
                raise ValueError(f"trip '{trip.id}' references an unknown node")
            if trip.departure_minute >= self.duration_minutes:
                raise ValueError(
                    f"trip '{trip.id}' must depart before the simulation ends"
                )

        steps = (self.duration_minutes + self.time_step_minutes - 1) // self.time_step_minutes
        if steps * max(1, len(self.trips)) > 250_000:
            raise ValueError(
                "scenario exceeds the simulation workload limit; reduce trips, "
                "duration, or time-step count"
            )
        if len(self.trips) * len(self.roads) > 10_000_000:
            raise ValueError(
                "scenario exceeds the route-assignment workload limit; reduce trips "
                "or road segments"
            )
        return self


class TripOutcome(StrictModel):
    trip_id: str
    status: Literal["completed", "in_progress", "unreachable"]
    route_road_ids: list[str]
    distance_km: float
    free_flow_minutes: float
    actual_travel_minutes: float
    departure_minute: float
    arrival_minute: float | None = None
    vehicle_count: int


class StepMetrics(StrictModel):
    minute: int
    active_vehicles: int
    completed_vehicles: int
    unreachable_trips: int
    average_speed_kph: float | None = None
    distance_travelled_km: float


class SimulationSummary(StrictModel):
    requested_trips: int
    completed_trips: int
    in_progress_trips: int
    unreachable_trips: int
    total_vehicles: int
    completed_vehicles: int
    completion_rate: float
    distance_km: float
    vehicle_travel_time_minutes: float
    average_trip_time_minutes: float | None
    average_speed_kph: float | None
    delay_minutes: float


class SimulationResult(StrictModel):
    scenario_name: str
    duration_minutes: int
    time_step_minutes: int
    summary: SimulationSummary
    timeline: list[StepMetrics]
    trips: list[TripOutcome]

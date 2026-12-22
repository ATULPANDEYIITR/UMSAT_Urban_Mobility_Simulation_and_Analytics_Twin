from __future__ import annotations

import pytest
from pydantic import ValidationError

from umsat.engine import SimulationEngine
from umsat.models import SimulationScenario


def scenario(**overrides: object) -> SimulationScenario:
    payload: dict[str, object] = {
        "name": "simple corridor",
        "nodes": [{"id": "A"}, {"id": "B"}, {"id": "C"}],
        "roads": [
            {
                "id": "AB",
                "source": "A",
                "target": "B",
                "length_km": 10,
                "free_flow_speed_kph": 60,
                "capacity_vehicles_per_hour": 1200,
            },
            {
                "id": "BC",
                "source": "B",
                "target": "C",
                "length_km": 5,
                "free_flow_speed_kph": 60,
                "capacity_vehicles_per_hour": 1200,
            },
        ],
        "trips": [
            {"id": "T1", "origin": "A", "destination": "C", "departure_minute": 0}
        ],
        "duration_minutes": 60,
        "time_step_minutes": 5,
    }
    payload.update(overrides)
    return SimulationScenario.model_validate(payload)


def test_trip_uses_directed_route_and_completes() -> None:
    result = SimulationEngine().run(scenario())
    trip = result.trips[0]
    assert trip.status == "completed"
    assert trip.route_road_ids == ["AB", "BC"]
    assert trip.distance_km == pytest.approx(15)
    assert result.summary.completed_trips == 1
    assert result.summary.completion_rate == 1
    assert trip.actual_travel_minutes == pytest.approx(15, rel=0.01)


def test_shortest_travel_time_route_is_selected() -> None:
    case = scenario(
        nodes=[{"id": "A"}, {"id": "B"}, {"id": "C"}, {"id": "D"}],
        roads=[
            {
                "id": "slow",
                "source": "A",
                "target": "D",
                "length_km": 2,
                "free_flow_speed_kph": 10,
                "capacity_vehicles_per_hour": 100,
            },
            {
                "id": "fast1",
                "source": "A",
                "target": "B",
                "length_km": 5,
                "free_flow_speed_kph": 100,
                "capacity_vehicles_per_hour": 1000,
            },
            {
                "id": "fast2",
                "source": "B",
                "target": "D",
                "length_km": 5,
                "free_flow_speed_kph": 100,
                "capacity_vehicles_per_hour": 1000,
            },
        ],
        trips=[{"id": "T1", "origin": "A", "destination": "D", "departure_minute": 0}],
    )
    assert SimulationEngine().run(case).trips[0].route_road_ids == ["fast1", "fast2"]


def test_disabled_road_is_not_used() -> None:
    case = scenario(
        roads=[
            {
                "id": "closed",
                "source": "A",
                "target": "C",
                "length_km": 1,
                "free_flow_speed_kph": 100,
                "capacity_vehicles_per_hour": 1000,
                "enabled": False,
            },
            {
                "id": "AB",
                "source": "A",
                "target": "B",
                "length_km": 10,
                "free_flow_speed_kph": 60,
                "capacity_vehicles_per_hour": 1200,
            },
            {
                "id": "BC",
                "source": "B",
                "target": "C",
                "length_km": 5,
                "free_flow_speed_kph": 60,
                "capacity_vehicles_per_hour": 1200,
            },
        ]
    )
    assert SimulationEngine().run(case).trips[0].route_road_ids == ["AB", "BC"]


def test_unreachable_trip_is_reported_without_crashing() -> None:
    case = scenario(
        roads=[
            {
                "id": "AB",
                "source": "A",
                "target": "B",
                "length_km": 1,
                "free_flow_speed_kph": 30,
                "capacity_vehicles_per_hour": 100,
            }
        ],
        trips=[{"id": "T1", "origin": "A", "destination": "C", "departure_minute": 0}],
    )
    result = SimulationEngine().run(case)
    assert result.trips[0].status == "unreachable"
    assert result.summary.unreachable_trips == 1
    assert result.summary.completed_trips == 0


def test_trip_that_does_not_finish_is_marked_in_progress() -> None:
    case = scenario(
        roads=[
            {
                "id": "AB",
                "source": "A",
                "target": "C",
                "length_km": 100,
                "free_flow_speed_kph": 10,
                "capacity_vehicles_per_hour": 500,
            }
        ],
        duration_minutes=10,
    )
    result = SimulationEngine().run(case)
    assert result.trips[0].status == "in_progress"
    assert result.summary.in_progress_trips == 1
    assert result.trips[0].arrival_minute is None


def test_origin_equal_destination_completes_without_road_travel() -> None:
    case = scenario(
        trips=[{"id": "T1", "origin": "A", "destination": "A", "departure_minute": 0}]
    )
    result = SimulationEngine().run(case)
    assert result.trips[0].status == "completed"
    assert result.trips[0].distance_km == 0
    assert result.summary.completed_vehicles == 1


def test_same_scenario_produces_identical_output() -> None:
    case = scenario()
    engine = SimulationEngine()
    assert engine.run(case).model_dump() == engine.run(case).model_dump()


def test_duplicate_ids_and_unknown_nodes_are_rejected() -> None:
    with pytest.raises(ValidationError, match="node IDs must be unique"):
        scenario(nodes=[{"id": "A"}, {"id": "A"}])
    with pytest.raises(ValidationError, match="unknown node"):
        scenario(
            roads=[
                {
                    "id": "bad",
                    "source": "A",
                    "target": "missing",
                    "length_km": 1,
                    "free_flow_speed_kph": 20,
                    "capacity_vehicles_per_hour": 100,
                }
            ]
        )


def test_departure_at_or_after_horizon_is_rejected() -> None:
    with pytest.raises(ValidationError, match="must depart before"):
        scenario(
            trips=[
                {
                    "id": "T1",
                    "origin": "A",
                    "destination": "C",
                    "departure_minute": 60,
                }
            ]
        )


def test_excessive_scenario_workload_is_rejected() -> None:
    many_trips = [
        {
            "id": f"T{i}",
            "origin": "A",
            "destination": "C",
            "departure_minute": 0,
        }
        for i in range(251)
    ]
    with pytest.raises(ValidationError, match="workload limit"):
        scenario(
            trips=many_trips,
            duration_minutes=1_000,
            time_step_minutes=1,
        )


def test_route_assignment_avoids_a_congested_direct_segment() -> None:
    case = scenario(
        nodes=[{"id": "A"}, {"id": "B"}, {"id": "D"}],
        roads=[
            {
                "id": "direct",
                "source": "A",
                "target": "D",
                "length_km": 2,
                "free_flow_speed_kph": 60,
                "capacity_vehicles_per_hour": 12,
            },
            {
                "id": "detour-1",
                "source": "A",
                "target": "B",
                "length_km": 1.5,
                "free_flow_speed_kph": 60,
                "capacity_vehicles_per_hour": 1200,
            },
            {
                "id": "detour-2",
                "source": "B",
                "target": "D",
                "length_km": 1.5,
                "free_flow_speed_kph": 60,
                "capacity_vehicles_per_hour": 1200,
            },
        ],
        trips=[
            {"id": "T1", "origin": "A", "destination": "D", "departure_minute": 0},
            {"id": "T2", "origin": "A", "destination": "D", "departure_minute": 0},
            {"id": "T3", "origin": "A", "destination": "D", "departure_minute": 0},
        ],
    )
    outcomes = SimulationEngine().run(case).trips
    assert outcomes[0].route_road_ids == ["direct"]
    assert outcomes[1].route_road_ids == ["direct"]
    assert outcomes[2].route_road_ids == ["detour-1", "detour-2"]


def test_excessive_route_assignment_workload_is_rejected() -> None:
    many_roads = [
        {
            "id": f"R{i}",
            "source": "A",
            "target": "B",
            "length_km": 1,
            "free_flow_speed_kph": 30,
            "capacity_vehicles_per_hour": 500,
        }
        for i in range(10_000)
    ]
    many_trips = [
        {
            "id": f"T{i}",
            "origin": "A",
            "destination": "B",
            "departure_minute": 0,
        }
        for i in range(1_001)
    ]
    with pytest.raises(ValidationError, match="route-assignment workload limit"):
        scenario(
            roads=many_roads,
            trips=many_trips,
            duration_minutes=1,
            time_step_minutes=1,
        )

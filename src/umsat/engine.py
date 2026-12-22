"""Deterministic mesoscopic traffic simulation and network analytics."""

from __future__ import annotations

import heapq
from dataclasses import dataclass

from .models import (
    MobilityTrip,
    RoadSegment,
    SimulationResult,
    SimulationScenario,
    SimulationSummary,
    StepMetrics,
    TripOutcome,
)

_BPR_ALPHA = 0.15
_BPR_BETA = 4.0
_EPSILON = 1e-9


@dataclass
class _VehicleGroup:
    trip: MobilityTrip
    route: list[RoadSegment]
    edge_index: int = 0
    remaining_km: float = 0.0
    travelled_km: float = 0.0
    elapsed_minutes: float = 0.0
    completed: bool = False

    def __post_init__(self) -> None:
        if self.route:
            self.remaining_km = self.route[0].length_km
        else:
            self.completed = True


@dataclass
class _MutableStep:
    minute: int
    active_vehicles: int
    completed_vehicles: int
    unreachable_trips: int
    distance_travelled_km: float = 0.0
    vehicle_minutes: float = 0.0


class SimulationEngine:
    """Run a deterministic, directed-road-network simulation.

    Congestion is represented with a BPR-style volume/capacity speed adjustment.
    It is a planning model, not a calibrated microscopic traffic simulator.
    """

    def run(self, scenario: SimulationScenario) -> SimulationResult:
        adjacency: dict[str, list[RoadSegment]] = {
            node.id: [] for node in scenario.nodes
        }
        roads_by_id = {road.id: road for road in scenario.roads}
        for road in scenario.roads:
            if road.enabled:
                adjacency[road.source].append(road)
        for outgoing in adjacency.values():
            outgoing.sort(key=lambda item: item.id)

        occupancy = {road.id: 0 for road in scenario.roads}
        pending = sorted(
            scenario.trips,
            key=lambda trip: (trip.departure_minute, trip.id),
        )
        pending_index = 0
        active: list[_VehicleGroup] = []
        all_vehicles: dict[str, _VehicleGroup] = {}
        unreachable: set[str] = set()
        timeline: list[_MutableStep] = []
        completed_vehicle_count = 0

        for start_minute in range(0, scenario.duration_minutes, scenario.time_step_minutes):
            end_minute = min(
                scenario.duration_minutes,
                start_minute + scenario.time_step_minutes,
            )
            step_duration = end_minute - start_minute

            while (
                pending_index < len(pending)
                and pending[pending_index].departure_minute < end_minute
            ):
                trip = pending[pending_index]
                pending_index += 1
                if trip.origin == trip.destination:
                    group = _VehicleGroup(trip=trip, route=[])
                    all_vehicles[trip.id] = group
                    completed_vehicle_count += trip.vehicle_count
                    continue
                route = self._shortest_path(
                    trip.origin,
                    trip.destination,
                    adjacency,
                    occupancy,
                    step_duration,
                )
                if route is None:
                    unreachable.add(trip.id)
                    continue
                group = _VehicleGroup(trip=trip, route=route)
                all_vehicles[trip.id] = group
                active.append(group)
                occupancy[route[0].id] += trip.vehicle_count

            step_distance = 0.0
            step_vehicle_minutes = 0.0
            for group in active:
                available_minutes = end_minute - max(
                    start_minute,
                    group.trip.departure_minute,
                )
                remaining_time = max(0.0, available_minutes)
                travelled_this_step = 0.0
                used_time = 0.0
                while remaining_time > _EPSILON and group.edge_index < len(group.route):
                    road = group.route[group.edge_index]
                    speed = self._speed_kph(
                        road,
                        occupancy[road.id],
                        step_duration,
                    )
                    time_to_clear = group.remaining_km / speed * 60.0
                    movement_time = min(remaining_time, time_to_clear)
                    distance = min(
                        group.remaining_km,
                        speed * movement_time / 60.0,
                    )
                    group.remaining_km -= distance
                    group.travelled_km += distance
                    travelled_this_step += distance
                    used_time += movement_time
                    remaining_time -= movement_time

                    if group.remaining_km <= _EPSILON:
                        group.edge_index += 1
                        if group.edge_index < len(group.route):
                            group.remaining_km = group.route[group.edge_index].length_km

                group.elapsed_minutes += used_time
                step_distance += travelled_this_step * group.trip.vehicle_count
                step_vehicle_minutes += used_time * group.trip.vehicle_count
                if group.edge_index >= len(group.route):
                    group.completed = True
                    completed_vehicle_count += group.trip.vehicle_count

            active = [group for group in active if not group.completed]
            occupancy = {road_id: 0 for road_id in roads_by_id}
            for group in active:
                current_road = group.route[group.edge_index]
                occupancy[current_road.id] += group.trip.vehicle_count

            active_count = sum(group.trip.vehicle_count for group in active)
            timeline.append(
                _MutableStep(
                    minute=end_minute,
                    active_vehicles=active_count,
                    completed_vehicles=completed_vehicle_count,
                    unreachable_trips=len(unreachable),
                    distance_travelled_km=step_distance,
                    vehicle_minutes=step_vehicle_minutes,
                )
            )

        outcomes: list[TripOutcome] = []
        completed_trips = 0
        in_progress_trips = 0
        completed_vehicles = 0
        weighted_distance = 0.0
        weighted_travel_time = 0.0
        weighted_delay = 0.0
        for trip in sorted(
            scenario.trips,
            key=lambda item: (item.departure_minute, item.id),
        ):
            if trip.id in unreachable:
                outcomes.append(
                    TripOutcome(
                        trip_id=trip.id,
                        status="unreachable",
                        route_road_ids=[],
                        distance_km=0.0,
                        free_flow_minutes=0.0,
                        actual_travel_minutes=0.0,
                        departure_minute=trip.departure_minute,
                        vehicle_count=trip.vehicle_count,
                    )
                )
                continue

            group = all_vehicles[trip.id]
            free_flow = sum(
                road.length_km / road.free_flow_speed_kph * 60.0
                for road in group.route
            )
            status = "completed" if group.completed else "in_progress"
            arrival = (
                trip.departure_minute + group.elapsed_minutes
                if group.completed
                else None
            )
            if group.completed:
                completed_trips += 1
                completed_vehicles += trip.vehicle_count
                weighted_distance += group.travelled_km * trip.vehicle_count
                weighted_travel_time += group.elapsed_minutes * trip.vehicle_count
                weighted_delay += max(
                    0.0,
                    group.elapsed_minutes - free_flow,
                ) * trip.vehicle_count
            else:
                in_progress_trips += 1

            outcomes.append(
                TripOutcome(
                    trip_id=trip.id,
                    status=status,
                    route_road_ids=[road.id for road in group.route],
                    distance_km=round(group.travelled_km, 6),
                    free_flow_minutes=round(free_flow, 6),
                    actual_travel_minutes=round(group.elapsed_minutes, 6),
                    departure_minute=trip.departure_minute,
                    arrival_minute=round(arrival, 6) if arrival is not None else None,
                    vehicle_count=trip.vehicle_count,
                )
            )

        requested = len(scenario.trips)
        average_trip_time = (
            weighted_travel_time / completed_vehicles if completed_vehicles else None
        )
        average_speed = (
            weighted_distance / (weighted_travel_time / 60.0)
            if weighted_travel_time > _EPSILON
            else None
        )
        summary = SimulationSummary(
            requested_trips=requested,
            completed_trips=completed_trips,
            in_progress_trips=in_progress_trips,
            unreachable_trips=len(unreachable),
            total_vehicles=sum(trip.vehicle_count for trip in scenario.trips),
            completed_vehicles=completed_vehicles,
            completion_rate=(completed_trips / requested if requested else 0.0),
            distance_km=round(weighted_distance, 6),
            vehicle_travel_time_minutes=round(weighted_travel_time, 6),
            average_trip_time_minutes=(
                round(average_trip_time, 6) if average_trip_time is not None else None
            ),
            average_speed_kph=round(average_speed, 6) if average_speed is not None else None,
            delay_minutes=round(weighted_delay, 6),
        )
        return SimulationResult(
            scenario_name=scenario.name,
            duration_minutes=scenario.duration_minutes,
            time_step_minutes=scenario.time_step_minutes,
            summary=summary,
            timeline=[
                StepMetrics(
                    minute=step.minute,
                    active_vehicles=step.active_vehicles,
                    completed_vehicles=step.completed_vehicles,
                    unreachable_trips=step.unreachable_trips,
                    average_speed_kph=(
                        round(
                            step.distance_travelled_km
                            / (step.vehicle_minutes / 60.0),
                            6,
                        )
                        if step.vehicle_minutes > _EPSILON
                        else None
                    ),
                    distance_travelled_km=round(step.distance_travelled_km, 6),
                )
                for step in timeline
            ],
            trips=outcomes,
        )

    def _shortest_path(
        self,
        origin: str,
        destination: str,
        adjacency: dict[str, list[RoadSegment]],
        occupancy: dict[str, int],
        step_minutes: int,
    ) -> list[RoadSegment] | None:
        queue: list[tuple[float, str]] = [(0.0, origin)]
        best: dict[str, float] = {origin: 0.0}
        previous: dict[str, tuple[str, RoadSegment]] = {}
        while queue:
            current_cost, current_node = heapq.heappop(queue)
            if current_cost > best.get(current_node, float("inf")):
                continue
            if current_node == destination:
                break
            for road in adjacency[current_node]:
                travel_time = self._travel_time_minutes(
                    road,
                    occupancy[road.id],
                    step_minutes,
                )
                candidate = current_cost + travel_time
                if candidate + _EPSILON < best.get(road.target, float("inf")):
                    best[road.target] = candidate
                    previous[road.target] = (current_node, road)
                    heapq.heappush(queue, (candidate, road.target))

        if destination not in best:
            return None
        path: list[RoadSegment] = []
        cursor = destination
        while cursor != origin:
            prior_node, road = previous[cursor]
            path.append(road)
            cursor = prior_node
        path.reverse()
        return path

    def _travel_time_minutes(
        self,
        road: RoadSegment,
        active_vehicles: int,
        step_minutes: int,
    ) -> float:
        return (
            road.length_km
            / self._speed_kph(road, active_vehicles, step_minutes)
            * 60.0
        )

    def _speed_kph(
        self,
        road: RoadSegment,
        active_vehicles: int,
        step_minutes: int,
    ) -> float:
        interval_capacity = road.capacity_vehicles_per_hour * step_minutes / 60.0
        volume_capacity = active_vehicles / max(interval_capacity, _EPSILON)
        congestion_factor = 1.0 + _BPR_ALPHA * volume_capacity**_BPR_BETA
        return road.free_flow_speed_kph / congestion_factor

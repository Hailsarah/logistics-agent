from datetime import datetime, timedelta
from ortools.constraint_solver import pywrapcp, routing_enums_pb2
import csv
from pathlib import Path
folder = Path(__file__).parent

with (folder / "deliveries.csv").open(encoding="utf-8-sig", newline="") as file:
    deliveries = sorted(csv.DictReader(file), key=lambda row: row["delivery_id"])

with (folder / "vehicles.csv").open(encoding="utf-8-sig", newline="") as file:
    vehicles = list(csv.DictReader(file))

delivery_ids = [delivery["delivery_id"] for delivery in deliveries]

if not deliveries or not vehicles:
    raise SystemExit("Add at least one delivery and one vehicle.")

if (
    any(not delivery_id or delivery_id == "DEPOT" for delivery_id in delivery_ids)
    or len(set(delivery_ids)) != len(delivery_ids)
):
    raise SystemExit("Delivery IDs must be unique, non-empty, and not DEPOT.")

location_ids = ["DEPOT"] + delivery_ids

with (folder / "travel_times.csv").open(encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    if reader.fieldnames != ["from_id"] + location_ids:
        raise SystemExit(
            "Travel-time columns must be from_id, DEPOT, then delivery IDs "
            "in alphabetical order."
        )
    rows = list(reader)

if len(rows) != len(location_ids) or {
    row["from_id"] for row in rows
} != set(location_ids):
    raise SystemExit("Travel-time rows must match DEPOT and the delivery IDs.")

rows_by_id = {row["from_id"]: row for row in rows}

try:
    times = [
        [int(rows_by_id[start][end]) for end in location_ids]
        for start in location_ids
    ]
    loads = [0] + [int(d["load_units"]) for d in deliveries]
    capacities = [int(v["capacity_units"]) for v in vehicles]

    if any(value < 0 for row in times for value in row):
        raise ValueError("Travel times cannot be negative.")
    if any(load <= 0 for load in loads[1:]):
        raise ValueError("Delivery loads must be positive.")
    if any(capacity <= 0 for capacity in capacities):
        raise ValueError("Vehicle capacities must be positive.")
except (KeyError, TypeError, ValueError) as error:
    raise SystemExit(f"Check travel times, loads and capacities: {error}")

names = ["Bekasi depot"] + delivery_ids
loads = [0] + [int(d["load_units"]) for d in deliveries]
capacities = [int(v["capacity_units"]) for v in vehicles]
time_format = "%Y-%m-%d %H:%M"

try:
    for delivery in deliveries:
        start = datetime.strptime(delivery["window_start"], time_format)
        end = datetime.strptime(delivery["window_end"], time_format)
        service = int(delivery["service_minutes"])

        if service < 0 or start + timedelta(minutes=service) > end:
            raise ValueError(f"Invalid delivery window for {delivery['delivery_id']}")

        print(f"{delivery['delivery_id']}: must finish by {end:%Y-%m-%d %H:%M}")

    for vehicle in vehicles:
        start = datetime.strptime(vehicle["shift_start"], time_format)
        end = datetime.strptime(vehicle["shift_end"], time_format)

        if start >= end:
            raise ValueError(f"Invalid shift for {vehicle['vehicle_id']}")

except (KeyError, ValueError) as error:
    raise SystemExit(f"Check the dates, times and service minutes: {error}")
manager = pywrapcp.RoutingIndexManager(len(names), len(capacities), 0)
routing = pywrapcp.RoutingModel(manager)

def travel_time(from_index, to_index):
    return times[manager.IndexToNode(from_index)][manager.IndexToNode(to_index)]

time_callback = routing.RegisterTransitCallback(travel_time)
routing.SetArcCostEvaluatorOfAllVehicles(time_callback)

def load_at_stop(index):
    return loads[manager.IndexToNode(index)]

load_callback = routing.RegisterUnaryTransitCallback(load_at_stop)
routing.AddDimensionWithVehicleCapacity(
    load_callback, 0, capacities, True, "Capacity"
)
# Use minutes from the earliest window or shift as the time scale.
window_starts = [
    datetime.strptime(d["window_start"], time_format) for d in deliveries
]
window_ends = [
    datetime.strptime(d["window_end"], time_format) for d in deliveries
]
shift_starts = [
    datetime.strptime(v["shift_start"], time_format) for v in vehicles
]
shift_ends = [
    datetime.strptime(v["shift_end"], time_format) for v in vehicles
]
service_minutes = [0] + [int(d["service_minutes"]) for d in deliveries]

origin = min(window_starts + shift_starts)
horizon = int((max(window_ends + shift_ends) - origin).total_seconds() / 60)

def minutes_from_origin(value):
    return int((value - origin).total_seconds() / 60)

def travel_and_service(from_index, to_index):
    from_node = manager.IndexToNode(from_index)
    to_node = manager.IndexToNode(to_index)
    return times[from_node][to_node] + service_minutes[from_node]

time_with_service = routing.RegisterTransitCallback(travel_and_service)
routing.AddDimension(
    time_with_service,
    horizon,  # Maximum waiting time at a location.
    horizon,  # Latest time on our scale.
    False,
    "Time",
)
time_dimension = routing.GetDimensionOrDie("Time")

for node, delivery in enumerate(deliveries, start=1):
    earliest = minutes_from_origin(window_starts[node - 1])
    latest_start = (
        minutes_from_origin(window_ends[node - 1])
        - service_minutes[node]
    )
    time_dimension.CumulVar(manager.NodeToIndex(node)).SetRange(
        earliest, latest_start
    )

for vehicle in range(len(vehicles)):
    shift_start = minutes_from_origin(shift_starts[vehicle])
    shift_end = minutes_from_origin(shift_ends[vehicle])
    time_dimension.CumulVar(routing.Start(vehicle)).SetRange(
        shift_start, shift_end
    )
    time_dimension.CumulVar(routing.End(vehicle)).SetRange(
        shift_start, shift_end
    )
settings = pywrapcp.DefaultRoutingSearchParameters()
settings.first_solution_strategy = (
    routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
)
solution = routing.SolveWithParameters(settings)

if solution is None:
    print("No route found. No review file was created.")
else:
    schedule_rows = []

    for vehicle in range(len(vehicles)):
        vehicle_id = vehicles[vehicle]["vehicle_id"]
        index = routing.Start(vehicle)
        scheduled = shift_starts[vehicle]
        stop_order = 1

        while True:
            node = manager.IndexToNode(index)
            arrival = scheduled

            if node == 0:
                service_start = arrival
                finish = arrival
                address = "Fictional Bekasi depot"
            else:
                service_start = max(arrival, window_starts[node - 1])
                finish = service_start + timedelta(minutes=service_minutes[node])
                address = deliveries[node - 1]["address"]

                if finish > window_ends[node - 1]:
                    raise SystemExit(
                        f"Schedule check failed for {names[node]}; no file created."
                    )

            if routing.IsEnd(index) and finish > shift_ends[vehicle]:
                raise SystemExit(
                    f"Shift exceeded for {vehicle_id}; no file created."
                )

            schedule_rows.append([
                "FICTIONAL DEMO - NOT FOR DISPATCH",
                vehicle_id,
                stop_order,
                names[node],
                address,
                arrival.strftime(time_format),
                service_start.strftime(time_format),
                finish.strftime(time_format),
                loads[node],
            ])

            if routing.IsEnd(index):
                break

            next_index = solution.Value(routing.NextVar(index))
            next_node = manager.IndexToNode(next_index)
            scheduled = finish + timedelta(minutes=times[node][next_node])
            index = next_index
            stop_order += 1

    output_path = folder / (
        f"fixed_schedule_{datetime.now():%Y%m%d_%H%M%S_%f}.csv"
    )
    with output_path.open("x", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([
            "status", "vehicle_id", "stop_order", "location", "address",
            "arrival", "service_start", "service_finish", "delivery_load_units",
        ])
        writer.writerows(schedule_rows)

    print(f"\nFixed schedule saved: {output_path}")
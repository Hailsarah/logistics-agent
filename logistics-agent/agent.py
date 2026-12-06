import csv
from pathlib import Path

file_path = Path(__file__).parent / "deliveries.csv"

with file_path.open(encoding="utf-8-sig", newline="") as file:
    deliveries = list(csv.DictReader(file))

print(f"Loaded {len(deliveries)} deliveries:")
for delivery in deliveries:
    print(f"  {delivery['delivery_id']}: {delivery['address']}")

vehicle_path = Path(__file__).parent / "vehicles.csv"

with vehicle_path.open(encoding="utf-8-sig", newline="") as file:
    vehicles = list(csv.DictReader(file))

print(f"Loaded {len(vehicles)} vehicles:")
for vehicle in vehicles:
    print(f"  {vehicle['vehicle_id']}: capacity {vehicle['capacity_units']}")

try:
    loads = [int(delivery["load_units"]) for delivery in deliveries]
    capacities = [int(vehicle["capacity_units"]) for vehicle in vehicles]

    if any(load <= 0 for load in loads) or any(capacity <= 0 for capacity in capacities):
        raise ValueError("Loads and capacities must be positive whole numbers.")
except (KeyError, ValueError) as error:
    raise SystemExit(f"Check the load and capacity columns: {error}")

total_load = sum(loads)
total_capacity = sum(capacities)

print(f"Total load: {total_load}")
print(f"Total vehicle capacity: {total_capacity}")

if total_load > total_capacity:
    print("Warning: total load exceeds total vehicle capacity.")
else:
    print("Total load is within total capacity; individual assignments still need checking.")
# Logistics Route Planning Prototype

A Python prototype for planning local delivery routes from a fictional Bekasi depot, using Google OR-Tools.

## Features

- Reads deliveries, vehicles and travel times from CSV files.
- Plans routes around vehicle capacity, delivery windows and shifts.
- Exports a fixed schedule for dispatcher review.

## Run on Windows

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install ortools==9.15.6755
.\.venv\Scripts\python.exe route_demo.py
```

Keep `deliveries.csv`, `vehicles.csv` and `travel_times.csv` in the project folder.

## Limitations

This is a work in progress using fictional addresses and travel times. **Do not use it for dispatch.** It currently assumes one depot; real road data, multiple branches and an AI assistant are planned but not yet implemented.

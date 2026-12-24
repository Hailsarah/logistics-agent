# Logistics Route Planning Prototype

A Python prototype for planning local delivery routes from a fictional Bekasi depot, using Google OR-Tools.

## Features

- Reads deliveries, vehicles and travel times from CSV files.
- Plans routes around vehicle capacity, delivery windows and shifts.
- Exports a fixed schedule for dispatcher review.
- Answers questions about a schedule using a local AI model (optional).

## Run on Windows

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe logistics-agent\route_demo.py
```

Run these from the repository root. Keep `deliveries.csv`, `vehicles.csv` and `travel_times.csv` there.

`route_demo.py` saves a new `fixed_schedule_*.csv` each time; the one in the repository is a sample. To check the input files and total capacity, run `.\.venv\Scripts\python.exe logistics-agent\agent.py.

## Ask about a schedule (optional)

Install [Ollama](https://ollama.com/download) and make sure it is running, then:

```powershell
ollama pull qwen2.5:3b
.\.venv\Scripts\python.exe logistics-agent\assistant.py
```

Enter a schedule filename, such as `fixed_schedule_20261206_201554_966468.csv`, then ask questions. Type `exit` to stop. The model can be wrong, so check its answers against the CSV.

## Limitations

This is a work in progress using fictional addresses and travel times. **Do not use it for dispatch.** It currently assumes one depot; real road data and multiple branches are planned but not yet implemented. The AI assistant only reads a schedule; it cannot plan or change routes.



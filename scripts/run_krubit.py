import os
import subprocess
import sys
import time
from pathlib import Path

scripts_dir = Path(__file__).resolve().parent
project_dir = scripts_dir.parent
ps_script = scripts_dir / "invoke-krubit.ps1"
logs_dir = project_dir / "logs"
logs_dir.mkdir(parents=True, exist_ok=True)
stdout_log = logs_dir / "krubit.stdout.log"
stderr_log = logs_dir / "krubit.stderr.log"

print("Starting Krubit Supervisor Daemon...", flush=True)

while True:
    try:
        now = time.strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{now}] Launching Krubit process via {ps_script.name}...", flush=True)
        with open(stdout_log, "a", encoding="utf-8") as out, open(stderr_log, "a", encoding="utf-8") as err:
            p = subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(ps_script),
                    "run",
                ],
                cwd=str(project_dir),
                stdout=out,
                stderr=err,
            )
            p.wait()
        
        now = time.strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{now}] Krubit exited with code {p.returncode}. Restarting in 5s...", flush=True)
    except Exception as e:
        now = time.strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{now}] Supervisor error: {e}. Retrying in 5s...", flush=True)
    time.sleep(5)

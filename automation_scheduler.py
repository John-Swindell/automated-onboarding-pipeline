import subprocess
import time
import sys
from datetime import datetime, timedelta

# Configuration
HOURS_TO_RUN = 24
SCRIPTS = [
    "offer_automation.py",
    "drive_access_provisioner.py"
]


def run_script(script_name):
    print(f"\n[Executing: {script_name}] at {datetime.now().strftime('%H:%M:%S')}")
    try:
        subprocess.run([sys.executable, script_name], check=False)
        print(f"Finished: {script_name}")
    except Exception as e:
        print(f"Error running {script_name}: {e}")


def main():
    end_time = datetime.now() + timedelta(hours=HOURS_TO_RUN)
    print(f"--- AUTOMATION SCHEDULER STARTED ---")

    while datetime.now() < end_time:
        for script in SCRIPTS:
            run_script(script)

        # Run every hour
        print(f"\nSleeping for 60 minutes...")
        time.sleep(3600)


if __name__ == "__main__":
    main()
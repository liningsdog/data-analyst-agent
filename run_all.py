"""
Run Both Frontend and Backend via Python
This script starts the FastAPI server and provides an interface to interact with it
"""

import subprocess
import sys
import threading
import time
import webbrowser
import signal


def run_server():
    """Run the FastAPI server"""
    subprocess.run(["python", "main.py"])


def run_demo():
    """Run the demo script"""
    subprocess.run(["python", "demo/run_analysis.py"])


def main():
    """Main entry point"""
    print("\n" + "=" * 60)
    print("  DATA ANALYST AGENT - FRONTEND & BACKEND")
    print("=" * 60)

    # Start the server in a subprocess
    print("\nStarting FastAPI server...")
    server_process = subprocess.Popen(
        ["python", "main.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

    # Wait for server to start
    time.sleep(3)

    # Open browser
    print("Opening browser at http://localhost:8000")
    webbrowser.open("http://localhost:8000")

    try:
        # Keep the script running while server runs
        while server_process.poll() is None:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\nStopping server...")
        server_process.terminate()

    print("\n" + "=" * 60)
    print("  Done!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()

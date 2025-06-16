import subprocess
import os
import signal
import sys
import time
import platform

PROJECT_DIR = os.path.join("src", "ai_text_adventure")


def main():
    os.chdir(PROJECT_DIR)

    # Start the backend process
    print("Starting backend server...")
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "backend"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        preexec_fn=os.setsid if os.name != "nt" else None,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    )

    try:
        # Give backend time to start
        time.sleep(2)

        # Start the frontend (Streamlit)
        print("Starting frontend (Streamlit)...")
        subprocess.run([sys.executable, "-m", "streamlit", "run",
                       os.path.join("frontend", "__main__.py")])

    finally:
        print("Shutting down backend server...")
        try:
            if os.name == "nt":
                backend_proc.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                os.killpg(os.getpgid(backend_proc.pid), signal.SIGTERM)
        except Exception as e:
            print(f"Error stopping backend: {e}")
        backend_proc.wait()


if __name__ == "__main__":
    main()

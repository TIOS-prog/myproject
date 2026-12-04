#!/usr/bin/env python3
"""
Homelander — Cross-platform installer and launcher.
Works on Linux, macOS, and Windows.
"""
import os
import sys
import subprocess
import venv
from pathlib import Path


PROJECT_ROOT = Path(__file__).parent.resolve()
VENV_DIR = PROJECT_ROOT / ".venv"
REQUIREMENTS = PROJECT_ROOT / "requirements.txt"
APP_ENTRY = PROJECT_ROOT / "src" / "finance_agent" / "app.py"


def venv_python() -> Path:
    """Return the path to the venv python executable."""
    if sys.platform == "win32":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def venv_streamlit() -> Path:
    """Return the path to the venv streamlit executable."""
    if sys.platform == "win32":
        return VENV_DIR / "Scripts" / "streamlit.exe"
    return VENV_DIR / "bin" / "streamlit"


def create_venv() -> bool:
    """Create virtual environment if it doesn't exist."""
    if VENV_DIR.exists():
        print(f"✓ Virtual environment already exists at {VENV_DIR}")
        return True
    print(f"Creating virtual environment at {VENV_DIR}...")
    try:
        venv.create(VENV_DIR, with_pip=True)
        print("✓ Virtual environment created")
        return True
    except Exception as e:
        print(f"✗ Failed to create virtual environment: {e}")
        return False


def install_deps() -> bool:
    """Install dependencies from requirements.txt."""
    python = venv_python()
    print(f"Installing dependencies using {python}...")
    try:
        subprocess.run([str(python), "-m", "pip", "install", "--upgrade", "pip"], check=True)
        subprocess.run([str(python), "-m", "pip", "install", "-r", str(REQUIREMENTS)], check=True)
        print("✓ Dependencies installed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install dependencies: {e}")
        return False


def run_app() -> int:
    """Run the Streamlit app."""
    streamlit = venv_streamlit()
    print(f"Starting Homelander with {streamlit}...")
    print("Opening http://localhost:8508 in your browser...")
    try:
        # Streamlit runs until interrupted
        return subprocess.call([str(streamlit), "run", str(APP_ENTRY)])
    except KeyboardInterrupt:
        print("\nStopped by user")
        return 0
    except Exception as e:
        print(f"✗ Failed to start app: {e}")
        return 1


def main():
    print("=" * 50)
    print("  Homelander — AI Financial Assistant")
    print("  Cross-platform installer / launcher")
    print("=" * 50)
    print()

    if not REQUIREMENTS.exists():
        print(f"✗ requirements.txt not found at {REQUIREMENTS}")
        return 1

    if not APP_ENTRY.exists():
        print(f"✗ App entry point not found at {APP_ENTRY}")
        return 1

    # Step 1: Create venv
    if not create_venv():
        return 1

    # Step 2: Install deps
    if not install_deps():
        return 1

    # Step 3: Run app
    return run_app()


if __name__ == "__main__":
    sys.exit(main())
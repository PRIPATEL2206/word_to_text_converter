"""Environment setup script."""
import subprocess
import sys
import os
from pathlib import Path


def setup():
    """Set up development environment."""
    print("Setting up Voice2Cursor development environment...")
    print("=" * 50)

    # Check Python version
    if sys.version_info < (3, 12):
        print(f"ERROR: Python 3.12+ required. Current: {sys.version}")
        sys.exit(1)
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor}")

    # Create virtual environment if not exists
    venv_path = Path(".venv")
    if not venv_path.exists():
        print("\nCreating virtual environment...")
        subprocess.run([sys.executable, "-m", "venv", ".venv"], check=True)
        print("✓ Virtual environment created")
    else:
        print("✓ Virtual environment exists")

    # Determine pip path
    if os.name == "nt":
        pip = str(venv_path / "Scripts" / "pip.exe")
        python = str(venv_path / "Scripts" / "python.exe")
    else:
        pip = str(venv_path / "bin" / "pip")
        python = str(venv_path / "bin" / "python")

    # Upgrade pip
    print("\nUpgrading pip...")
    subprocess.run([python, "-m", "pip", "install", "--upgrade", "pip"], check=True)

    # Install dependencies
    print("\nInstalling dependencies...")
    subprocess.run([pip, "install", "-r", "requirements.txt"], check=True)
    print("✓ Dependencies installed")

    # Create directories
    for dir_name in ["logs", "data", "resources"]:
        Path(dir_name).mkdir(exist_ok=True)
    print("✓ Directories created")

    # Copy .env if not exists
    env_path = Path(".env")
    if not env_path.exists():
        example = Path(".env.example")
        if example.exists():
            import shutil
            shutil.copy(example, env_path)
            print("✓ .env created from .env.example")

    print("\n" + "=" * 50)
    print("Setup complete!")
    print("\nNext steps:")
    print("  1. Activate venv: .venv\\Scripts\\activate")
    print("  2. Edit .env with your settings")
    print("  3. Run: python -m src.main")
    print("=" * 50)


if __name__ == "__main__":
    setup()

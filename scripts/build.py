"""Build script for creating Windows executable.

Handles OneDrive/long-path issues by copying to a temp build directory.
"""
import subprocess
import sys
import shutil
import os
import tempfile
from pathlib import Path


def has_problematic_path(path: Path) -> bool:
    """Check if path has spaces/special chars that break PyInstaller."""
    path_str = str(path)
    return " " in path_str or "&" in path_str or len(path_str) > 100


def build():
    """Build Voice2Cursor executable using PyInstaller."""
    print("=" * 50)
    print("Building Voice2Cursor...")
    print("=" * 50)

    project_root = Path(__file__).parent.parent.resolve()
    build_dir = project_root  # Default: build in place

    # If path is problematic (OneDrive, spaces), copy to a safe temp location
    if has_problematic_path(project_root):
        build_dir = Path("C:/temp/voice2cursor_build")
        print(f"\n⚠ Project path has spaces/special chars (OneDrive detected)")
        print(f"  Copying to safe build path: {build_dir}")

        if build_dir.exists():
            shutil.rmtree(build_dir)

        # Copy source files only (skip .venv, build artifacts)
        ignore = shutil.ignore_patterns(
            '.venv', 'venv', '__pycache__', 'build', 'dist',
            '*.pyc', '.git', 'logs', 'data', '*.db',
        )
        shutil.copytree(project_root, build_dir, ignore=ignore)
        print(f"  ✓ Project copied\n")

    os.chdir(build_dir)

    # Clean previous builds
    for dir_name in ["build", "dist"]:
        path = Path(dir_name)
        if path.exists():
            shutil.rmtree(path)
            print(f"Cleaned {dir_name}/")

    # Ensure resources dir exists (icon is optional)
    Path("resources").mkdir(exist_ok=True)

    # Build PyInstaller command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=Voice2Cursor",
        "--onefile",
        "--windowed",
        "--hidden-import=PyQt6",
        "--hidden-import=PyQt6.QtCore",
        "--hidden-import=PyQt6.QtGui",
        "--hidden-import=PyQt6.QtWidgets",
        "--hidden-import=sounddevice",
        "--hidden-import=faster_whisper",
        "--hidden-import=pyperclip",
        "--hidden-import=keyboard",
        "--hidden-import=numpy",
        "--hidden-import=loguru",
        "--hidden-import=pydantic",
        "--noconfirm",
        "src/main.py",
    ]

    # Add icon only if it exists
    icon_path = Path("resources/icon.ico")
    if icon_path.exists():
        cmd.insert(-1, f"--icon={icon_path}")

    # Add resources dir only if it has files
    if any(Path("resources").iterdir()):
        cmd.insert(-1, "--add-data=resources;resources")

    # Only collect faster_whisper if installed
    try:
        import faster_whisper
        cmd.insert(-1, "--collect-all=faster_whisper")
        cmd.insert(-1, "--collect-all=ctranslate2")
    except ImportError:
        print("Note: faster_whisper not installed, skipping collect")

    print(f"\nBuild directory: {Path.cwd()}")
    print(f"Running PyInstaller...\n")

    result = subprocess.run(cmd, capture_output=False)

    if result.returncode == 0:
        exe_path = Path("dist/Voice2Cursor.exe")
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)

            # Copy exe back to original project if we used temp dir
            if build_dir != project_root:
                dest = project_root / "dist"
                dest.mkdir(exist_ok=True)
                final_exe = dest / "Voice2Cursor.exe"
                shutil.copy2(exe_path, final_exe)
                print(f"\n✓ Executable copied back to: {final_exe}")
            else:
                final_exe = exe_path.absolute()

            print(f"\n{'=' * 50}")
            print(f"  BUILD SUCCESSFUL!")
            print(f"  Output: {final_exe}")
            print(f"  Size:   {size_mb:.1f} MB")
            print(f"{'=' * 50}")
        else:
            print("\nBuild completed but executable not found.")
    else:
        print(f"\nBuild FAILED with exit code {result.returncode}")
        sys.exit(1)


if __name__ == "__main__":
    build()

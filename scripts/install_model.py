"""Download and install Whisper model."""
import sys


def install_model(model_size: str = "base"):
    """Download Faster-Whisper model."""
    print(f"Downloading Faster-Whisper model: {model_size}")
    print("This may take a few minutes...")

    try:
        from faster_whisper import WhisperModel

        print(f"\nLoading model '{model_size}'...")
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        print(f"✓ Model '{model_size}' downloaded and ready!")
        print(f"\nAvailable models: tiny, base, small, medium, large-v2, large-v3")

    except ImportError:
        print("ERROR: faster-whisper not installed.")
        print("Run: pip install faster-whisper")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    size = sys.argv[1] if len(sys.argv) > 1 else "base"
    install_model(size)

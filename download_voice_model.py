"""Download the small Indian English offline speech model used by J.A.R.V.I.S."""

from __future__ import annotations

from pathlib import Path
import shutil
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

MODEL_NAME = "vosk-model-small-en-in-0.4"
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"
MODELS = Path(__file__).resolve().parent / "models"


def safe_extract(archive: ZipFile, destination: Path) -> None:
    """Reject paths outside the download directory and unexpected archive roots."""
    root = destination.resolve()
    for member in archive.infolist():
        member_path = Path(member.filename)
        if not member_path.parts or member_path.parts[0] != MODEL_NAME:
            raise ValueError("The downloaded archive has an unexpected structure.")
        target = (root / member_path).resolve()
        if not target.is_relative_to(root):
            raise ValueError("The downloaded archive contains an unsafe path.")
        mode = (member.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            raise ValueError("The downloaded archive contains a symbolic link.")
    archive.extractall(root)


def main() -> int:
    MODELS.mkdir(exist_ok=True)
    final = MODELS / MODEL_NAME
    if (final / "conf").is_dir() and (final / "am").is_dir():
        print("Voice model is already installed.")
        return 0
    if final.exists():
        print(f"The existing folder looks incomplete: {final}")
        print("Rename or delete that incomplete model folder, then run setup again.")
        return 1

    print("Downloading the offline Indian English voice model (about 36 MB)...")
    try:
        with tempfile.TemporaryDirectory(dir=MODELS) as temp:
            temp_dir = Path(temp)
            archive_path = temp_dir / "voice.zip"
            with urlopen(MODEL_URL, timeout=60) as response, archive_path.open("wb") as out:
                total = 0
                while True:
                    chunk = response.read(1024 * 256)
                    if not chunk:
                        break
                    out.write(chunk)
                    total += len(chunk)
                    print(f"\rDownloaded {total / (1024 * 1024):.1f} MB", end="", flush=True)
            print("\nExtracting voice model...")
            extracted = temp_dir / "extracted"
            extracted.mkdir()
            with ZipFile(archive_path) as archive:
                safe_extract(archive, extracted)
            source = extracted / MODEL_NAME
            if not (source / "conf").is_dir() or not (source / "am").is_dir():
                raise ValueError("The downloaded voice model is incomplete.")
            shutil.move(str(source), str(final))
        print("Offline voice model installed successfully.")
        return 0
    except Exception as exc:
        print(f"\nCould not install the voice model: {exc}")
        print("Check your internet connection and run setup.bat again.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

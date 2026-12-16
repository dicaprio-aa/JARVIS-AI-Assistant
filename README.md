# J.A.R.V.I.S — Personal AI Assistant

A work-in-progress Windows desktop assistant combining local Ollama chat, voice, webcam-based hand tracking and selected computer controls. Created by Ashiq S.

## Features

- Local text chat with Ollama (`llama3.2:3b`); context lasts for the current session.
- English push-to-talk input using Vosk and spoken responses using a Windows voice.
- Optional webcam view and hand tracking with MediaPipe: pinch to toggle a panel or enable hand mouse to point and click.
- Optional clap watcher that can open the assistant while the watcher is running. Loud noises may also trigger it.
- Selected voice/text commands for apps, websites, folders, search, media keys and keyboard shortcuts.

This is an experimental project. Commands are explicitly matched, not unrestricted computer control. Persistent memory, a wake word, arbitrary file operations and hand-gesture typing are not implemented. The camera, microphone and gestures require a real Windows PC to verify. The small English speech model can mishear commands.

## Requirements

- 64-bit Windows, Python 3.10 or later (Python 3.14.11 was used during setup), and a microphone; a webcam is required for gestures.
- [Ollama](https://ollama.com/download/windows), running locally. An NVIDIA GPU is optional.
- Internet for installation and model downloads. After installation, local chat, speech and hand recognition can work offline; web searches and websites need internet.

## Setup

1. Install Python and Ollama, then open a new terminal.
2. Download the local model:

   ```powershell
   ollama pull llama3.2:3b
   ```

3. Double-click `setup.bat` for voice packages and the Indian-English speech model.
4. Double-click `setup_video.bat` for camera packages and the hand tracking model.
5. Start the vision interface with `start_video.bat`. Keep Ollama running.

Camera capture begins when **START CAMERA** is selected. **HAND MOUSE** is opt-in: point with your index finger and pinch to click. Press **Escape** to stop hand mouse. The microphone is used when TALK is pressed or the clap watcher is enabled.

To use clap-to-open, close the main app and run `start_clap_watcher.bat`. Keep the watcher open or minimized; it releases the microphone while the app it launches is open. It must be started again after a Windows restart unless the user adds its shortcut to Startup. Clap detection may mistake loud noises for claps.

## Example controls

Press TALK and say an English command, or type it:

- `Open Notepad`, `Open Chrome`, `Open YouTube`, `Open Downloads`
- `Open file` or `Open folder` to select an item; `Search Google for astronomy`
- `Volume up`, `Mute`, `Pause music`, `Next track`
- `Press Enter`, `Copy`, `Paste`, `Type text hello there`

Keyboard commands run after three seconds so you can focus the destination window. `Type text` replaces the clipboard contents before pasting. Only the implemented commands are supported; running arbitrary shell commands and deleting files are intentionally not supported by this version.

## Project layout

- `jarvis/brain.py`: Ollama chat and local time/date.
- `jarvis/voice.py`: Vosk speech input and Windows speech output.
- `jarvis/video_app.py`: webcam UI, hand tracking and assistant controls.
- `jarvis/pc_control.py`: explicit PC command mapping.
- `jarvis/clap.py`, `clap_watcher.py`: optional clap-to-open watcher.
- `models/` and `.venv/` are created during setup and excluded from Git.

## Validation and limitations

Run `python -m unittest discover -s tests -v` for the included core tests. Audio input, camera, hand mouse, Windows speech and Windows keyboard controls need to be tested on the target machine. Do not treat screenshots or simulated showcase animations as proof of tested functionality.

# Bird Family webcam edition

Bird Family uses the laptop webcam and a printed nest marker. The birds and nest are drawn in perspective on top of the live camera feed. Move or turn the marker while keeping it in view and the flock moves with it. The title screen has an animated flock and a course selector.

## Run on macOS

See the [macOS download and setup](../README.md#play-on-macos). It uses the same Python gameplay and printed marker as the Windows edition. To run from source, use Python 3.13 and allow camera access for your terminal if macOS asks. To build the Mac app on a Mac, run `python -m PyInstaller --noconfirm macos.spec` after installing the same dependencies and PyInstaller version below.

## Run the portable Windows demo

1. [Download the Windows Edition ZIP](https://github.com/shubanck2006/BirdFamily/releases/latest/download/BirdFamily-Windows-Edition.zip), extract it, and keep its files together.
2. Open [**Print AR Marker.pdf**](assets/Print%20AR%20Marker.pdf) and print it on A4 at **Actual size** or **100%**. Leave the white border around the marker. Place the sheet on a well-lit desk.
3. Double-click **BirdFamily-AR.exe**, select a course, and click **Play webcam AR**. Aim the laptop webcam at the whole marker. Start about 40–70 cm away, with space around the paper in the camera view.
4. Click a chick or a spot on the course to steer the mother bird. WASD and the arrow keys also work. Gather the flock, then click the glowing nest. Esc pauses or resumes.

## Courses

- **Cedar Hollow** has five chicks, wildflowers, and miniature cedars.
- **Riverbend** has six chicks and three blue wind rings that give a brief speed boost.
- **Sunset Ridge** has seven chicks that roam. Click one to follow it as it moves.

Each course has a target time. Personal bests are saved on this PC separately for webcam and practice flights.

If the camera is unavailable, close any app using it and check **Windows Settings → Privacy & security → Camera → Let desktop apps access your camera**. Click **Retry camera** or press **C** to switch cameras. If tracking pauses, bring the whole marker back into view. **Practice** runs the same mission with a simulated desk and camera, so you can rehearse before printing.

## Run from source

From this folder, in a Python 3.13 environment:

```powershell
python -m pip install -r requirements.txt
python main.py
```

To produce a portable folder from the same environment:

```powershell
python -m pip install pyinstaller==6.22.3
python -m PyInstaller --onedir --windowed --name BirdFamily-AR --add-data "assets/marker.png;assets" main.py
```

Copy **assets/Print AR Marker.pdf** and **START HERE.txt** into `dist/BirdFamily-AR` before sharing that folder.

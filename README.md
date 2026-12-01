# Bird Family · The Way Home

Guide the mother bird, gather the chicks, and lead the flock back to its nest. The Windows and macOS editions use a laptop webcam and a printed marker to place the course on a real surface. The Unity project also contains a desktop meadow mission and an iOS room AR mission.

## Easiest Windows download

1. **[Download the Windows Edition ZIP](https://github.com/shubanck2006/BirdFamily/releases/latest/download/BirdFamily-Windows-Edition.zip)** and choose **Extract All**.
2. Open **BirdFamily-AR.exe** in the extracted folder. Keep the **_internal** folder beside it. Unity, Python, and a phone are optional for this build.
3. Select **Cedar Hollow**. Click **Practice** to play immediately with a simulated camera, or print the included **Print AR Marker.pdf** on A4 at **100%** and click **Play webcam AR**. Keep the white border and all four corners visible.
4. Click a chick or use **WASD** or the arrow keys. Gather five chicks and click the glowing nest. **Esc** pauses. **C** switches cameras.

Riverbend adds wind rings and six chicks. Sunset Ridge has seven roaming chicks. For printing, camera troubleshooting, or rebuilding the EXE, see the [Windows Edition guide](windows_ar/README.md).

## Play on macOS

1. Download the ZIP for [Apple Silicon](https://github.com/shubanck2006/BirdFamily/releases/latest/download/BirdFamily-macOS-arm64.zip) or [Intel](https://github.com/shubanck2006/BirdFamily/releases/latest/download/BirdFamily-macOS-x86_64.zip). Both builds require **macOS 14 or newer**. **Apple menu → About This Mac** shows your chip or processor.
2. Extract the ZIP and open **Bird Family.app**. The same three courses and **Practice** mode are included. The app is ad-hoc signed and has not been notarized. If macOS prompts at first open, follow [Apple's instructions for opening downloaded apps](https://support.apple.com/en-us/102445).
3. For **Play webcam AR**, allow camera access and use the included **Print AR Marker.pdf**. If you declined the camera request, open **System Settings → Privacy & Security → Camera** and allow Bird Family.

## Open the project for a presentation

Get the **[full project source ZIP](https://github.com/shubanck2006/BirdFamily/releases/latest/download/BirdFamily-Unity-Project.zip)** or clone the repository.

```powershell
git clone https://github.com/shubanck2006/BirdFamily.git
cd BirdFamily
.\Showcase.cmd
```

You can also double-click **Showcase.cmd** in the extracted source folder. The first run downloads the matching Windows build from this repository’s release and checks its SHA-256. Later runs reuse the local build and work offline. If installed, **Unity 2021.3.45f2** opens **SampleScene** with the **ContentManager** selected, and VS Code opens the project with these files ready:

| File | What to demonstrate |
| --- | --- |
| [ContentManager.cs](Assets/Scripts/ContentManager.cs) | Input, UI hit testing, and how the scene creates a bird |
| [BabyBird.cs](Assets/Scripts/BabyBird.cs) | How a chick finds and follows a mother |
| [tracking.py](windows_ar/tracking.py) | Marker detection, pose estimation, and projection |
| [main.py](windows_ar/main.py) | How chick pickup changes the game state and how the nest completes the mission |

Use `.\Showcase.cmd -GameOnly` for just the game or `.\Showcase.cmd -EditorsOnly` to open the editors with no game download. If Unity already has this project open, choose **Bird Family → Open Showcase Scene** in its menu. If your Unity Editor is in a custom location, set **BIRDFAMILY_UNITY_EXE** to its full path before launching. Missing editors are skipped.

On macOS, run `./Showcase.command` from the source folder to open the same game and editor views. The first run downloads the app and later runs use it offline. Use `--game-only` or `--editors-only` to open those components separately. For a custom Unity install, set **BIRDFAMILY_UNITY_APP** to the full path of its Unity.app bundle.

For the live demo, slowly turn the printed marker so the panel can see the course move with it, then collect the chicks and finish the mission. Use the editor windows to explain one specific piece of the project.

## Play or build the Unity project

1. Install **[Unity 2021.3.45f2](https://unity.com/releases/editor/whats-new/2021.3.45f2)**. In Unity Hub, choose **Projects → Add → Add project from disk**, then pick the extracted project folder.
2. Open **Assets → Scenes → TheWayHome**, press **Play**, and click **Take flight**. This scene runs the desktop meadow mission inside the editor. The historical **SampleScene** is available for the AR component walkthrough.
3. To make a desktop build, open **File → Build Settings**, choose **PC, Mac & Linux Standalone**, make sure **TheWayHome** is enabled, and choose **Build**.

## Run the Unity mission on iPhone or iPad

Install iOS Build Support for the Unity editor, switch the project to iOS, and choose **Bird Family → Export iOS Demo**. On a Mac with Xcode, open the exported project, sign it with your development team, and run it on an ARKit-capable device. In the app, tap **Set up the room**, scan a floor or tabletop, then tap a clear spot to place the nest. See the [full Unity and iOS setup](DEMO.md).

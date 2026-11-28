# Bird Family · The Way Home

Bird Family is a rear-camera AR game on iPhone and iPad. Place a nest on a real floor or tabletop, guide the mother bird to gather five chicks, and bring the flock home. The HUD tracks the objective and flight time. Finish within 22 seconds to meet the optional time goal. The desktop edition plays the same mission in a low-poly meadow.

## Download and play

**[Download Bird Family (Unity project ZIP)](https://github.com/shubanck2006/BirdFamily/releases/latest/download/BirdFamily-Unity-Project.zip)**

1. Extract the ZIP. Install **Unity 2021.1.17f1** through Unity Hub if needed. [Unity download](https://unity.com/releases/editor/whats-new/2021.1.17f1)
2. In Unity Hub, choose **Projects → Add → Add project from disk**. Select the extracted **BirdFamily** folder and open it.
3. In Unity’s **Project** panel, double-click **Assets → Scenes → TheWayHome**. Press **Play**, then click **Take flight**.

Click or tap a point in the meadow to fly there. On a keyboard, use **WASD** or **the arrow keys** to steer directly, **Space** to start, and **Esc** to pause or resume.

To clone the project with Git, run the following command and add the resulting `BirdFamily` folder to Unity Hub.

```sh
git clone https://github.com/shubanck2006/BirdFamily.git
```

## Make a desktop build

Open **File → Build Settings**, choose **PC, Mac & Linux Standalone**, and select your target operating system. Confirm that `Assets/Scenes/TheWayHome.unity` is enabled, then choose **Build** and a folder under `Builds`. Launch the app Unity creates there. Keep the generated files together when moving or sharing the build.

## Run on an iPhone or iPad

1. Add **iOS Build Support** for this Unity editor in Unity Hub. In Unity, open **File → Build Settings**, select **iOS**, and click **Switch Platform**.
2. Choose **Bird Family → Export iOS Demo**. The exported Xcode project appears under `Builds/iOS`.
3. On a Mac, open `Unity-iPhone.xcodeproj` in Xcode. Choose your signing team, select your connected ARKit-capable iPhone or iPad, and press **Run**.
4. Launch **BirdFamily** and allow camera access. Tap **Set up the room**, sweep the camera slowly over a clear floor or tabletop, and tap the surface to place the nest. Tap chicks or points on the surface to steer. When all five chicks join, tap the glowing nest to bring them home.

[Detailed device signing steps and the original AR scene](DEMO.md)

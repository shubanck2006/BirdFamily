# Bird Family · The Way Home

Lead the mother bird to gather five chicks, then bring the flock back to the glowing nest. The iOS edition anchors the course to a real floor or tabletop through the rear camera. On desktop, the same mission takes place in a meadow. The 22-second time goal is optional.

For the portable Windows webcam build and the one-command editor walkthrough, see the [main README](README.md).

## Play in Unity

Open this folder as a project in Unity **2021.3.45f2**. Open **Assets → Scenes → TheWayHome** and press **Play**. This is the default scene for new player builds. [Unity 2021.3.45f2 download](https://unity.com/releases/editor/whats-new/2021.3.45f2)

- Click or tap the meadow to fly to a point. On a keyboard, use WASD or the arrow keys to steer directly.
- Fly near each chick to recruit it. The objective changes when the fifth chick joins.
- Use the pause button or Esc to pause. Resume, restart, or replay from the menus.

## Show it on an iPhone or iPad

1. In Unity Hub, add **iOS Build Support** to the Unity editor. Open the project, go to **File → Build Settings**, select **iOS**, and click **Switch Platform**.
2. Check that **ARKit** and **Initialize XR on Startup** are enabled under **Project Settings → XR Plug-in Management → iOS**. Choose **Bird Family → Export iOS Demo**. Unity writes an Xcode project under **Builds/iOS** for both landscape orientations.
3. On a Mac with Xcode, open **Unity-iPhone.xcodeproj**. Select the **Unity-iPhone** target, open **Signing & Capabilities**, enable **Automatically manage signing**, and choose your team. If Xcode reports that the bundle identifier is unavailable, change it to one your team can use.
4. Connect and unlock an ARKit-capable device, select it as the run destination in Xcode, and press **Run**. Accept the trust and Developer Mode prompts if your device requests them.

Windows can export the Xcode project. Signing and installing it on a device require Xcode on a Mac. See [Unity’s iOS build process](https://docs.unity3d.com/2021.3/Documentation/Manual/iphone-BuildProcess.html) and [Apple’s device setup](https://developer.apple.com/documentation/xcode/running-your-app-on-simulated-or-physical-devices).

## Play the room mission

1. Launch **BirdFamily**, allow camera access, and tap **Set up the room**.
2. Move the phone slowly over a well-lit, clear floor or tabletop. Tap an open spot, away from the edge, to place the nest. The game fits the course to the detected surface. If placement asks for more room, scan a wider area and try again.
3. Tap chicks or points on the surface to steer the mother bird. Pan or tilt the phone to bring chicks into view. After all five join, tap the glowing nest to finish the mission.
4. If tracking drops, movement and the timer pause while the camera reacquires the surface. Use **Move nest** from Pause or Results to set up in another spot. **Restart flight** and **Fly again** reuse the current nest.

The earlier camera playground is in **Assets/Scenes/SampleScene.unity**. To build it separately, enable it as the first scene and build through Unity's Build Settings with ARKit enabled. It needs an ARKit-capable device and camera permission.

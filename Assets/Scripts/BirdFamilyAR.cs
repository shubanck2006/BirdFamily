using System.Collections.Generic;
using Unity.Collections;
using UnityEngine;
using UnityEngine.XR.ARFoundation;
using UnityEngine.XR.ARSubsystems;

// Keeps the mission in its own local coordinates while ARKit refines the nest's world pose.
internal sealed class BirdFamilyAR
{
    private static readonly float[] CourseScales = { 0.08f, 0.065f, 0.05f, 0.04f };
    private static readonly float[] PlacementAngles = { 0f, -45f, 45f, -90f, 90f, -135f, 135f, 180f };
    private readonly List<ARRaycastHit> hits = new List<ARRaycastHit>();
    private readonly ARPlaneManager planes;
    private readonly ARRaycastManager raycasts;
    private readonly ARAnchorManager anchors;
    private readonly ARCameraManager cameraManager;
    private ARAnchor nest;

    public Camera View { get; }
    public bool HasNest => nest != null;
    public bool Tracking => ARSession.state == ARSessionState.SessionTracking &&
        HasNest && !nest.pending && nest.trackingState == TrackingState.Tracking;

    public BirdFamilyAR(Transform parent)
    {
        GameObject rig = new GameObject("Bird Family AR rig");
        rig.SetActive(false);
        rig.transform.SetParent(parent, false);
        ARSessionOrigin origin = rig.AddComponent<ARSessionOrigin>();

        GameObject cameraObject = new GameObject("Rear AR Camera");
        cameraObject.tag = "MainCamera";
        cameraObject.transform.SetParent(rig.transform, false);
        View = cameraObject.AddComponent<Camera>();
        View.clearFlags = CameraClearFlags.SolidColor;
        View.backgroundColor = new Color(0.03f, 0.09f, 0.08f);
        View.nearClipPlane = 0.02f;
        View.farClipPlane = 20f;
        cameraObject.AddComponent<AudioListener>();
        cameraObject.AddComponent<ARPoseDriver>();
        cameraManager = cameraObject.AddComponent<ARCameraManager>();
        cameraManager.requestedFacingDirection = CameraFacingDirection.World;
        cameraObject.AddComponent<ARCameraBackground>();
        origin.camera = View;

        planes = rig.AddComponent<ARPlaneManager>();
        planes.requestedDetectionMode = PlaneDetectionMode.Horizontal;
        raycasts = rig.AddComponent<ARRaycastManager>();
        anchors = rig.AddComponent<ARAnchorManager>();

        GameObject sessionObject = new GameObject("Bird Family AR Session");
        sessionObject.transform.SetParent(rig.transform, false);
        sessionObject.AddComponent<ARSession>();
        sessionObject.AddComponent<ARInputManager>();
        rig.SetActive(true);
    }

    public string PlacementInstructions
    {
        get
        {
            if (ARSession.state == ARSessionState.Unsupported)
                return "Room play needs an iPhone or iPad with ARKit support.";
            if (!cameraManager.permissionGranted)
                return "Allow Camera access for BirdFamily in Settings.";
            if (ARSession.state != ARSessionState.SessionTracking)
                return "Point the camera at a well-lit surface and move slowly.";
            return planes.trackables.count > 0
                ? "Tap a clear floor or tabletop to place the nest."
                : "Pan slowly over a clear floor or tabletop to scan it.";
        }
    }

    public bool TryPlace(Vector2 pointer, Transform course, Vector3 home, float halfWidth, float halfDepth,
        out string guidance)
    {
        guidance = PlacementInstructions;
        if (ARSession.state != ARSessionState.SessionTracking || anchors.subsystem == null ||
            !raycasts.Raycast(pointer, hits, TrackableType.PlaneWithinPolygon))
            return false;

        foreach (ARRaycastHit hit in hits)
        {
            ARPlane plane = planes.GetPlane(hit.trackableId);
            if (plane == null || plane.subsumedBy != null || plane.alignment != PlaneAlignment.HorizontalUp ||
                plane.trackingState != TrackingState.Tracking)
                continue;

            Vector3 forward = Vector3.ProjectOnPlane(View.transform.forward, Vector3.up);
            if (forward.sqrMagnitude < 0.01f)
                forward = Vector3.ProjectOnPlane(hit.pose.position - View.transform.position, Vector3.up);
            Quaternion facing = forward.sqrMagnitude > 0.01f
                ? Quaternion.LookRotation(forward, Vector3.up)
                : Quaternion.identity;
            Quaternion preferred = facing * Quaternion.Inverse(Quaternion.LookRotation(-home, Vector3.up));

            NativeArray<Vector2> trackedBoundary = plane.boundary;
            if (!trackedBoundary.IsCreated || trackedBoundary.Length < 3)
                continue;
            Vector2[] boundary = trackedBoundary.ToArray();
            Matrix4x4 worldToSurface = plane.transform.worldToLocalMatrix;

            // Use the biggest course that fits the detected surface and leave room around the nest.
            foreach (float scale in CourseScales)
            foreach (float angle in PlacementAngles)
            {
                Quaternion yaw = Quaternion.AngleAxis(angle, Vector3.up) * preferred;
                if (!FitsSurface(boundary, worldToSurface, hit.pose.position, yaw, scale, home, halfWidth, halfDepth))
                    continue;

                nest = anchors.AttachAnchor(plane, new Pose(hit.pose.position, yaw));
                if (nest == null)
                {
                    guidance = "The nest couldn't lock on. Hold the phone steady and tap again.";
                    return false;
                }

                course.localScale = Vector3.one * scale;
                UpdateCoursePose(course, home);
                return true;
            }

            // The closest valid surface owns the tap, even if a larger surface is behind it.
            guidance = "Scan more of this surface or tap farther from its edge.";
            return false;
        }

        guidance = "Tap a clear floor or tabletop where you can see its surface.";
        return false;
    }

    public void UpdateCoursePose(Transform course, Vector3 home)
    {
        Transform anchor = nest.transform;
        course.SetPositionAndRotation(anchor.position - anchor.rotation * (home * course.localScale.x), anchor.rotation);
    }

    public void RemoveNest()
    {
        if (nest != null)
            Object.Destroy(nest.gameObject);
        nest = null;
    }

    private static bool FitsSurface(Vector2[] boundary, Matrix4x4 worldToSurface, Vector3 nestPosition,
        Quaternion rotation, float scale, Vector3 home, float halfWidth, float halfDepth)
    {
        for (int corner = 0; corner < 4; corner++)
        {
            Vector3 point = new Vector3((corner & 1) == 0 ? -halfWidth : halfWidth, 0f,
                (corner & 2) == 0 ? -halfDepth : halfDepth);
            Vector3 world = nestPosition + rotation * ((point - home) * scale);
            Vector3 local = worldToSurface.MultiplyPoint3x4(world);
            if (!Contains(boundary, new Vector2(local.x, local.z)))
                return false;
        }

        return true;
    }

    // ARKit plane boundaries are convex. Test either winding and accept points on the edge.
    private static bool Contains(Vector2[] boundary, Vector2 point)
    {
        bool positive = false;
        bool negative = false;
        for (int i = 0; i < boundary.Length; i++)
        {
            Vector2 start = boundary[i];
            Vector2 edge = boundary[(i + 1) % boundary.Length] - start;
            Vector2 delta = point - start;
            float cross = edge.x * delta.y - edge.y * delta.x;
            positive |= cross > 0.000001f;
            negative |= cross < -0.000001f;
            if (positive && negative)
                return false;
        }

        return positive || negative;
    }
}

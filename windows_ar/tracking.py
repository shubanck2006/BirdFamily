"""Track the printed nest card in unmodified webcam pixels."""

from dataclasses import dataclass

import cv2
import numpy as np

MARKER_ID = 7
MARKER_SIDE_METERS = 0.16
_HALF = MARKER_SIDE_METERS / 2
# IPPE square corner order: printed top-left, top-right, bottom-right, bottom-left.
_CORNERS = np.array(
    [[-_HALF, _HALF, 0], [_HALF, _HALF, 0], [_HALF, -_HALF, 0], [-_HALF, -_HALF, 0]],
    dtype=np.float64,
)


@dataclass
class Pose:
    """Marker-local metres, with positive Z pointing out of the printed face."""

    rotation: np.ndarray
    translation: np.ndarray
    camera_matrix: np.ndarray
    corners: np.ndarray

    def project(self, points) -> np.ndarray:
        points = np.asarray(points, dtype=np.float64).reshape(-1, 3)
        if not len(points):
            return np.empty((0, 2))
        camera_points = points @ self.rotation.T + self.translation
        pixels = camera_points @ self.camera_matrix.T
        visible = camera_points[:, 2] > 0.015
        pixels[visible, :2] /= pixels[visible, 2:3]
        pixels[~visible, :2] = np.nan
        return pixels[:, :2]

    def ray_to_floor(self, pixel) -> tuple[float, float] | None:
        x, y = pixel
        intrinsics = self.camera_matrix
        ray = np.array([(x - intrinsics[0, 2]) / intrinsics[0, 0],
                        (y - intrinsics[1, 2]) / intrinsics[1, 1], 1.0])
        normal = self.rotation[:, 2]
        denominator = np.dot(normal, ray)
        if abs(denominator) < 0.015:
            return None
        distance = np.dot(normal, self.translation) / denominator
        if distance <= 0.015:
            return None
        local = self.rotation.T @ (ray * distance - self.translation)
        return float(local[0]), float(local[1])


class Tracker:
    """Detect the nest marker and estimate its pose using approximate intrinsics."""

    def __init__(self):
        self.dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        params = cv2.aruco.DetectorParameters()
        params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
        self.detector = cv2.aruco.ArucoDetector(self.dictionary, params)
        self.previous = None
        self.resolution = None

    def update(self, frame_bgr) -> Pose | None:
        if frame_bgr is None or not frame_bgr.size:
            self.previous = None
            return None
        height, width = frame_bgr.shape[:2]
        if (width, height) != self.resolution:
            self.previous = None
            self.resolution = (width, height)
        # Typical 62-degree laptop webcam horizontal field of view. Keep square pixels.
        focal = width / (2 * np.tan(np.deg2rad(31)))
        camera = np.array([[focal, 0, (width - 1) / 2], [0, focal, (height - 1) / 2],
                           [0, 0, 1]], dtype=np.float64)
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        found, ids, _ = self.detector.detectMarkers(gray)
        if ids is None or np.count_nonzero(ids == MARKER_ID) != 1:
            self.previous = None
            return None
        corners = found[int(np.flatnonzero(ids == MARKER_ID)[0])].reshape(4, 2).astype(np.float64)
        if cv2.contourArea(corners.astype(np.float32)) < 600:
            self.previous = None
            return None

        ok, rotations, translations, _ = cv2.solvePnPGeneric(
            _CORNERS, corners, camera, None, flags=cv2.SOLVEPNP_IPPE_SQUARE
        )
        candidates = list(zip(rotations, translations)) if ok else []
        # The iterative fit also handles nearly front-facing poses where IPPE can be unstable.
        ok, rotation, translation = cv2.solvePnP(
            _CORNERS, corners, camera, None, flags=cv2.SOLVEPNP_ITERATIVE
        )
        if ok:
            candidates.append((rotation, translation))
        best = None
        best_score = float("inf")
        for rotation, translation in candidates:
            rotation = cv2.Rodrigues(rotation)[0]
            translation = translation.reshape(3)
            if translation[2] <= 0.05 or np.dot(rotation[:, 2], translation) >= -0.025:
                continue
            pose = Pose(rotation, translation, camera, corners)
            error = float(np.sqrt(np.mean(np.sum((pose.project(_CORNERS) - corners) ** 2, axis=1))))
            if not np.isfinite(error) or error > 2.5:
                continue
            score = error
            if self.previous is not None:
                score += 0.7 * np.linalg.norm(rotation - self.previous.rotation)
            if score < best_score:
                best, best_score = pose, score
        if best is not None and self.previous is not None:
            shift = np.max(np.linalg.norm(best.corners - self.previous.corners, axis=1))
            if shift < 5 and np.linalg.norm(best.rotation - self.previous.rotation) < 0.22:
                # Filter slight steady-hand jitter without lagging behind a moved card.
                blend = 0.68
                matrix = (1 - blend) * self.previous.rotation + blend * best.rotation
                left, _, right = np.linalg.svd(matrix)
                best.rotation = left @ right
                best.translation = (1 - blend) * self.previous.translation + blend * best.translation
        self.previous = best
        return best

from __future__ import annotations

import base64
import importlib.util
import math
from typing import Any


class HandTrackingService:
    def __init__(self) -> None:
        self._hands = None

    def status(self) -> dict[str, Any]:
        return {
            "opencv_installed": importlib.util.find_spec("cv2") is not None,
            "mediapipe_installed": importlib.util.find_spec("mediapipe") is not None,
            "ready": importlib.util.find_spec("cv2") is not None and importlib.util.find_spec("mediapipe") is not None,
        }

    def _load(self) -> Any:
        if not self.status()["ready"]:
            raise RuntimeError("OpenCV and MediaPipe are not installed in this runtime")
        if self._hands is None:
            import mediapipe as mp

            self._hands = mp.solutions.hands.Hands(
                static_image_mode=True,
                max_num_hands=2,
                min_detection_confidence=0.6,
                min_tracking_confidence=0.5,
            )
        return self._hands

    @staticmethod
    def _distance(first: list[float], second: list[float]) -> float:
        return math.sqrt(sum((a - b) ** 2 for a, b in zip(first[:2], second[:2])))

    def _gesture(self, hands: list[list[list[float]]]) -> str:
        if not hands:
            return "none"
        landmarks = hands[0]
        if len(landmarks) < 21:
            return "none"
        wrist = landmarks[0]
        tips = [landmarks[index] for index in (4, 8, 12, 16, 20)]
        pips = [landmarks[index] for index in (2, 6, 10, 14, 18)]
        extended = []
        for tip, pip in zip(tips, pips):
            extended.append(self._distance(tip, wrist) > self._distance(pip, wrist) * 1.08)
        thumb_tip, index_tip = landmarks[4], landmarks[8]
        if self._distance(thumb_tip, index_tip) < 0.09:
            return "pinch"
        if len(hands) == 2:
            return "two_hands"
        if all(extended):
            return "open_palm"
        if not any(extended[1:]):
            return "closed_fist"
        if extended[1] and extended[2] and not extended[3] and not extended[4]:
            return "victory"
        if extended[0] and not any(extended[1:]):
            return "thumbs_up"
        return "pointing"

    def recognize(self, image_base64: str) -> dict[str, Any]:
        try:
            encoded = image_base64.split(",", 1)[1] if image_base64.startswith("data:") else image_base64
            image_bytes = base64.b64decode(encoded, validate=True)
        except (IndexError, ValueError) as error:
            raise ValueError("Invalid camera image") from error
        if len(image_bytes) > 15_000_000:
            raise ValueError("Camera image is too large")
        try:
            import cv2
            import numpy as np

            array = np.frombuffer(image_bytes, dtype=np.uint8)
            image = cv2.imdecode(array, cv2.IMREAD_COLOR)
            if image is None:
                raise ValueError("Could not decode camera image")
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            result = self._load().process(rgb)
            hands: list[list[list[float]]] = []
            if result.multi_hand_landmarks:
                for hand in result.multi_hand_landmarks:
                    hands.append([[point.x, point.y, point.z] for point in hand.landmark])
            return {"success": True, "gesture": self._gesture(hands), "hands": hands, "width": image.shape[1], "height": image.shape[0]}
        except RuntimeError:
            raise
        except Exception as error:
            raise RuntimeError(f"Hand tracking failed: {error}") from error

    def close(self) -> None:
        if self._hands is not None:
            self._hands.close()
            self._hands = None

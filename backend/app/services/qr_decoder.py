import cv2
import numpy as np

from app.exceptions import qr_not_found


def decode_qr(image_bytes: bytes) -> str:
    if not image_bytes:
        raise qr_not_found()

    encoded = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    if image is None:
        raise qr_not_found()

    detector = cv2.QRCodeDetector()
    decoded, points, _ = detector.detectAndDecode(image)
    if points is None or not decoded.strip():
        raise qr_not_found()

    return decoded.strip()


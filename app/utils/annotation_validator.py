from typing import Dict, Any, Optional, List
from app.models.annotation import AnnotationType


class AnnotationValidator:
    """Validator for annotation geometry."""

    @staticmethod
    def validate_bbox(geometry: Dict[str, Any], image_width: int, image_height: int) -> tuple[bool, List[str]]:
        """Validate bounding box geometry."""
        errors = []

        required_fields = ["x", "y", "width", "height"]
        for field in required_fields:
            if field not in geometry:
                errors.append(f"Missing required field: {field}")

        if errors:
            return False, errors

        x, y = geometry["x"], geometry["y"]
        w, h = geometry["width"], geometry["height"]

        # Check boundaries
        if x < 0 or y < 0:
            errors.append(f"Coordinates cannot be negative: x={x}, y={y}")

        if w <= 0 or h <= 0:
            errors.append(f"Width and height must be positive: w={w}, h={h}")

        if x + w > image_width:
            errors.append(f"BBox exceeds image width: x+w={x + w} > {image_width}")

        if y + h > image_height:
            errors.append(f"BBox exceeds image height: y+h={y + h} > {image_height}")

        return len(errors) == 0, errors

    @staticmethod
    def validate_polygon(geometry: Dict[str, Any], image_width: int, image_height: int) -> tuple[bool, List[str]]:
        """Validate polygon geometry."""
        errors = []

        if "points" not in geometry:
            return False, ["Missing required field: points"]

        points = geometry["points"]

        if len(points) < 3:
            errors.append("Polygon must have at least 3 points")

        for i, point in enumerate(points):
            if len(point) != 2:
                errors.append(f"Point {i} must have exactly 2 coordinates")
                continue

            x, y = point[0], point[1]
            if x < 0 or x > image_width:
                errors.append(f"Point {i} x-coordinate out of bounds: {x}")
            if y < 0 or y > image_height:
                errors.append(f"Point {i} y-coordinate out of bounds: {y}")

        return len(errors) == 0, errors

    @staticmethod
    def validate_keypoints(geometry: Dict[str, Any], image_width: int, image_height: int) -> tuple[bool, List[str]]:
        """Validate keypoints geometry."""
        errors = []

        if "keypoints" not in geometry:
            return False, ["Missing required field: keypoints"]

        keypoints = geometry["keypoints"]

        for i, kp in enumerate(keypoints):
            if len(kp) not in [2, 3]:
                errors.append(f"Keypoint {i} must have 2 or 3 values [x, y] or [x, y, visibility]")
                continue

            x, y = kp[0], kp[1]
            if x < 0 or x > image_width:
                errors.append(f"Keypoint {i} x-coordinate out of bounds: {x}")
            if y < 0 or y > image_height:
                errors.append(f"Keypoint {i} y-coordinate out of bounds: {y}")

            if len(kp) == 3:  # Visibility flag
                v = kp[2]
                if v not in [0, 1, 2]:
                    errors.append(f"Keypoint {i} visibility must be 0, 1, or 2")

        return len(errors) == 0, errors

    @staticmethod
    def validate_geometry(
            annotation_type: AnnotationType,
            geometry: Dict[str, Any],
            image_width: int,
            image_height: int
    ) -> tuple[bool, List[str]]:
        """Validate geometry based on annotation type."""

        validators = {
            AnnotationType.BBOX: AnnotationValidator.validate_bbox,
            AnnotationType.POLYGON: AnnotationValidator.validate_polygon,
            AnnotationType.KEYPOINTS: AnnotationValidator.validate_keypoints,
        }

        validator = validators.get(annotation_type)
        if not validator:
            return True, []  # No validation for unsupported types

        return validator(geometry, image_width, image_height)

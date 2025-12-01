import os
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image
from fastapi import UploadFile, HTTPException


class ImageValidator:
    """Validator for uploaded images."""

    # Supported formats
    ALLOWED_FORMATS = {"JPEG", "PNG", "BMP", "TIFF", "WEBP"}
    ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}

    # Size limits
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    MIN_WIDTH = 32
    MIN_HEIGHT = 32
    MAX_WIDTH = 10000
    MAX_HEIGHT = 10000

    @staticmethod
    async def validate_image(file: UploadFile) -> dict:
        """
        Validate uploaded image file.

        Returns:
            dict with validation results: {"valid": bool, "errors": list, "metadata": dict}
        """
        result = {
            "valid": True,
            "errors": [],
            "metadata": {}
        }

        # Check filename
        if not file.filename or file.filename.strip() == "":
            result["valid"] = False
            result["errors"].append("No filename provided")
            return result

        # Check extension
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in ImageValidator.ALLOWED_EXTENSIONS:
            result["valid"] = False
            result["errors"].append(
                f"Invalid file extension '{file_ext}'. "
                f"Allowed: {', '.join(ImageValidator.ALLOWED_EXTENSIONS)}"
            )
            return result

        # Read file content
        try:
            contents = await file.read()
            await file.seek(0)  # Reset file pointer
        except Exception as e:
            result["valid"] = False
            result["errors"].append(f"Failed to read file: {str(e)}")
            return result

        # Check file size
        file_size = len(contents)
        if file_size > ImageValidator.MAX_FILE_SIZE:
            result["valid"] = False
            result["errors"].append(
                f"File too large ({file_size:,} bytes). "
                f"Maximum: {ImageValidator.MAX_FILE_SIZE:,} bytes"
            )
            return result

        if file_size == 0:
            result["valid"] = False
            result["errors"].append("File is empty")
            return result

        # Validate image using Pillow
        try:
            img = Image.open(file.file)

            # Verify image integrity
            img.verify()

            # Re-open for metadata extraction (verify closes the file)
            await file.seek(0)
            img = Image.open(file.file)

            # Check format
            if img.format not in ImageValidator.ALLOWED_FORMATS:
                result["valid"] = False
                result["errors"].append(
                    f"Unsupported image format '{img.format}'. "
                    f"Allowed: {', '.join(ImageValidator.ALLOWED_FORMATS)}"
                )
                return result

            # Check dimensions
            width, height = img.size
            if width < ImageValidator.MIN_WIDTH or height < ImageValidator.MIN_HEIGHT:
                result["valid"] = False
                result["errors"].append(
                    f"Image too small ({width}x{height}). "
                    f"Minimum: {ImageValidator.MIN_WIDTH}x{ImageValidator.MIN_HEIGHT}"
                )
                return result

            if width > ImageValidator.MAX_WIDTH or height > ImageValidator.MAX_HEIGHT:
                result["valid"] = False
                result["errors"].append(
                    f"Image too large ({width}x{height}). "
                    f"Maximum: {ImageValidator.MAX_WIDTH}x{ImageValidator.MAX_HEIGHT}"
                )
                return result

            # Extract metadata
            result["metadata"] = {
                "width": width,
                "height": height,
                "format": img.format,
                "color_mode": img.mode,
                "file_size": file_size
            }

        except (IOError, SyntaxError) as e:
            result["valid"] = False
            result["errors"].append(f"Invalid or corrupted image file: {str(e)}")
            return result
        except Exception as e:
            result["valid"] = False
            result["errors"].append(f"Image validation failed: {str(e)}")
            return result
        finally:
            await file.seek(0)  # Reset file pointer

        return result

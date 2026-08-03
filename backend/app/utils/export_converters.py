import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime
import xml.etree.ElementTree as ET
from xml.dom import minidom


class COCOConverter:
    """Convert annotations to COCO JSON format."""

    @staticmethod
    def convert(
            images: List[Dict],
            annotations: List[Dict],
            labels: List[Dict],
            dataset_info: Dict
    ) -> Dict[str, Any]:
        """
        Convert to COCO format.

        COCO format structure:
        {
          "info": {...},
          "licenses": [...],
          "images": [...],
          "annotations": [...],
          "categories": [...]
        }
        """
        coco_data = {
            "info": {
                "description": dataset_info.get("name", "Dataset"),
                "version": "1.0",
                "year": datetime.now().year,
                "contributor": dataset_info.get("author", "Unknown"),
                "date_created": datetime.now().isoformat()
            },
            "licenses": [],
            "images": [],
            "annotations": [],
            "categories": []
        }

        # Add categories (labels)
        for label in labels:
            coco_data["categories"].append({
                "id": label["id"],
                "name": label["name"],
                "supercategory": label.get("supercategory", "object")
            })

        # Add images
        for img in images:
            coco_data["images"].append({
                "id": img["id"],
                "file_name": img["file_name"],
                "width": img["width"],
                "height": img["height"],
                "date_captured": img.get("date_captured", ""),
                "license": 0,
                "coco_url": "",
                "flickr_url": ""
            })

        # Add annotations
        annotation_id = 1
        for ann in annotations:
            coco_ann = {
                "id": annotation_id,
                "image_id": ann["image_id"],
                "category_id": ann["label_id"],
                "iscrowd": ann.get("iscrowd", 0)
            }

            # Convert geometry based on type
            if ann["type"] == "bbox":
                # COCO bbox format: [x, y, width, height]
                geom = ann["geometry"]
                coco_ann["bbox"] = [
                    geom["x"],
                    geom["y"],
                    geom["width"],
                    geom["height"]
                ]
                coco_ann["area"] = geom["width"] * geom["height"]

            elif ann["type"] == "polygon":
                # COCO segmentation format: [[x1,y1,x2,y2,...]]
                points = ann["geometry"]["points"]
                flat_points = [coord for point in points for coord in point]
                coco_ann["segmentation"] = [flat_points]

                # Calculate bbox from polygon
                xs = [p[0] for p in points]
                ys = [p[1] for p in points]
                x_min, x_max = min(xs), max(xs)
                y_min, y_max = min(ys), max(ys)
                coco_ann["bbox"] = [x_min, y_min, x_max - x_min, y_max - y_min]
                coco_ann["area"] = (x_max - x_min) * (y_max - y_min)

            coco_data["annotations"].append(coco_ann)
            annotation_id += 1

        return coco_data


class YOLOConverter:
    """Convert annotations to YOLO format."""

    @staticmethod
    def convert_annotation(
            annotation: Dict,
            image_width: int,
            image_height: int,
            label_id_to_class: Dict[int, int],
            yolo_mode: str = "segmentation"
    ) -> str:
        """
        Convert single annotation to YOLO format.
        Supports both Detection (bbox) and Segmentation (polygon).
        All coordinates normalized to [0, 1]
        """
        label_id = annotation["label_id"]
        if label_id not in label_id_to_class:
            return None

        class_id = label_id_to_class[label_id]
        
        if annotation["type"] == "bbox" or (annotation["type"] == "polygon" and yolo_mode == "bbox"):
            # YOLO format: <class_id> <x_center> <y_center> <width> <height>
            geom = annotation["geometry"]
            if annotation["type"] == "polygon":
                points = geom["points"]
                if not points:
                    return None
                if len(points) > 0 and isinstance(points[0], (int, float)):
                    xs = points[0::2]
                    ys = points[1::2]
                else:
                    xs = [p[0] for p in points]
                    ys = [p[1] for p in points]
                x = min(xs)
                y = min(ys)
                w = max(xs) - x
                h = max(ys) - y
            else:
                x = geom["x"]
                y = geom["y"]
                w = geom["width"]
                h = geom["height"]

            x_center = (x + w / 2) / image_width
            y_center = (y + h / 2) / image_height
            norm_width = w / image_width
            norm_height = h / image_height

            return f"{class_id} {x_center:.6f} {y_center:.6f} {norm_width:.6f} {norm_height:.6f}"
            
        elif annotation["type"] == "polygon":
            # YOLO Segmentation format: <class_id> <x1> <y1> <x2> <y2> ... <xn> <yn>
            points = annotation["geometry"]["points"]
            if not points:
                return None
                
            coords = []
            if len(points) > 0 and isinstance(points[0], (int, float)):
                # Flat array: [x1, y1, x2, y2, ...]
                for i in range(0, len(points), 2):
                    if i + 1 < len(points):
                        nx = points[i] / image_width
                        ny = points[i+1] / image_height
                        coords.append(f"{nx:.6f} {ny:.6f}")
            else:
                # Nested array: [[x1, y1], [x2, y2], ...]
                for pt in points:
                    nx = pt[0] / image_width
                    ny = pt[1] / image_height
                    coords.append(f"{nx:.6f} {ny:.6f}")
            
            return f"{class_id} {' '.join(coords)}"

        return None
    @staticmethod
    def create_yaml_config(
            class_names: List[str],
            train_images_path: str = "images/train",
            val_images_path: str = "images/val"
    ) -> str:
        """
        Create YOLO datasets YAML configuration.

        Example:
        path: /path/to/datasets
        train: images/train
        val: images/val

        names:
          0: person
          1: car
        """
        yaml_content = f"""# Dataset configuration for YOLO
path: .
train: {train_images_path}
val: {val_images_path}

# Classes
names:
"""
        for idx, name in enumerate(class_names):
            yaml_content += f"  {idx}: {name}\n"

        return yaml_content


class PascalVOCConverter:
    """Convert annotations to Pascal VOC XML format."""

    @staticmethod
    def convert_image(
            image: Dict,
            annotations: List[Dict],
            label_id_to_name: Dict[int, str]
    ) -> str:
        """
        Convert image and its annotations to Pascal VOC XML.

        Pascal VOC XML structure:
        <annotation>
          <folder>...</folder>
          <filename>...</filename>
          <size>...</size>
          <object>...</object>
        </annotation>
        """
        root = ET.Element("annotation")

        # Add folder
        ET.SubElement(root, "folder").text = "images"

        # Add filename
        ET.SubElement(root, "filename").text = image["file_name"]

        # Add path
        ET.SubElement(root, "path").text = image["file_name"]

        # Add source
        source = ET.SubElement(root, "source")
        ET.SubElement(source, "database").text = "Unknown"

        # Add size
        size = ET.SubElement(root, "size")
        ET.SubElement(size, "width").text = str(image["width"])
        ET.SubElement(size, "height").text = str(image["height"])
        ET.SubElement(size, "depth").text = "3"

        # Add segmented
        ET.SubElement(root, "segmented").text = "0"

        # Add objects (annotations)
        for ann in annotations:
            if ann["type"] != "bbox":
                continue

            label_name = label_id_to_name.get(ann["label_id"], "unknown")
            geom = ann["geometry"]

            obj = ET.SubElement(root, "object")
            ET.SubElement(obj, "name").text = label_name
            ET.SubElement(obj, "pose").text = "Unspecified"
            ET.SubElement(obj, "truncated").text = "0"
            ET.SubElement(obj, "difficult").text = str(ann.get("difficult", 0))

            bndbox = ET.SubElement(obj, "bndbox")
            ET.SubElement(bndbox, "xmin").text = str(int(geom["x"]))
            ET.SubElement(bndbox, "ymin").text = str(int(geom["y"]))
            ET.SubElement(bndbox, "xmax").text = str(int(geom["x"] + geom["width"]))
            ET.SubElement(bndbox, "ymax").text = str(int(geom["y"] + geom["height"]))

        # Pretty print XML
        xml_str = ET.tostring(root, encoding="unicode")
        dom = minidom.parseString(xml_str)
        return dom.toprettyxml(indent="  ")


class CSVConverter:
    """Convert annotations to CSV format."""

    @staticmethod
    def convert(
            images: List[Dict],
            annotations: List[Dict],
            labels: List[Dict]
    ) -> List[List[str]]:
        """
        Convert to CSV format.

        CSV columns:
        image_id, image_name, width, height, label_id, label_name,
        annotation_type, x, y, width, height, confidence, geometry_json
        """
        label_id_to_name = {label["id"]: label["name"] for label in labels}
        image_id_to_info = {img["id"]: img for img in images}

        rows = []
        rows.append([
            "image_id", "image_name", "image_width", "image_height",
            "annotation_id", "label_id", "label_name", "annotation_type",
            "bbox_x", "bbox_y", "bbox_width", "bbox_height",
            "confidence", "geometry_json"
        ])

        for ann in annotations:
            img = image_id_to_info.get(ann["image_id"])
            if not img:
                continue

            label_name = label_id_to_name.get(ann["label_id"], "unknown")

            # Extract bbox coordinates
            bbox_x, bbox_y, bbox_w, bbox_h = "", "", "", ""
            if ann["type"] == "bbox":
                geom = ann["geometry"]
                bbox_x = geom["x"]
                bbox_y = geom["y"]
                bbox_w = geom["width"]
                bbox_h = geom["height"]
            elif ann["type"] == "polygon":
                # Calculate bbox from polygon
                points = ann["geometry"]["points"]
                xs = [p[0] for p in points]
                ys = [p[1] for p in points]
                bbox_x = min(xs)
                bbox_y = min(ys)
                bbox_w = max(xs) - min(xs)
                bbox_h = max(ys) - min(ys)

            rows.append([
                img["id"],
                img["file_name"],
                img["width"],
                img["height"],
                ann["id"],
                ann["label_id"],
                label_name,
                ann["type"],
                bbox_x,
                bbox_y,
                bbox_w,
                bbox_h,
                ann.get("confidence", ""),
                json.dumps(ann["geometry"])
            ])

        return rows

"""
VitaScan AI — Image Domain Validator

Validates uploaded images BEFORE they reach the disease classifier.
Checks:
1. File integrity — is it a valid, non-corrupted image?
2. Structural validity — dimensions, channels, format
3. Domain heuristics — does it resemble medical imaging for the selected category?
4. Rejects non-medical / out-of-distribution images early
"""

import logging
import os
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

# ---------- Configuration per disease module ----------

DOMAIN_CONFIG = {
    "dementia": {
        "description": "MRI Brain Scan (grayscale medical imaging)",
        "min_dimension": 64,
        "max_dimension": 4096,
        "expected_channels": None,  # Accept both grayscale and RGB MRIs
        "max_color_saturation": 0.35,  # MRI scans are mostly grayscale
        "min_edge_density": 0.02,  # Medical images have structural edges
        "file_types": ["image"],
    },
    "breast_cancer": {
        "description": "Breast Ultrasound / Histopathology Image",
        "min_dimension": 64,
        "max_dimension": 4096,
        "expected_channels": None,
        "max_color_saturation": None,  # Histopathology can be colorful (H&E stain)
        "min_edge_density": 0.02,
        "file_types": ["image"],
    },
    "malaria": {
        "description": "Blood Smear Microscopy Image",
        "min_dimension": 64,
        "max_dimension": 4096,
        "expected_channels": None,
        "max_color_saturation": None,
        "min_edge_density": 0.02,
        "file_types": ["image"],
    },
    "anemia": {
        "description": "Clinical Tabular Data (CSV)",
        "file_types": ["csv"],
    },
}


class ImageValidationError(Exception):
    """Raised when image fails pre-inference validation."""
    pass


class DomainValidationError(Exception):
    """Raised when image does not match expected medical domain."""
    pass


def validate_image_integrity(file_path: str) -> dict:
    """
    Stage 1: Validate that the file is a readable, non-corrupted image.
    Returns image metadata if valid.
    """
    try:
        with Image.open(file_path) as img:
            img.verify()  # Verify integrity without loading full data

        # Re-open after verify (verify() makes the object unusable)
        with Image.open(file_path) as img:
            width, height = img.size
            mode = img.mode
            img_format = img.format

            return {
                "width": width,
                "height": height,
                "mode": mode,
                "format": img_format,
                "channels": len(img.getbands()),
            }
    except Exception as e:
        logger.warning(f"Image integrity check failed for {file_path}: {e}")
        raise ImageValidationError(
            f"The uploaded file is not a valid image or is corrupted. Details: {str(e)}"
        )


def validate_image_structure(file_path: str, disease_type: str) -> dict:
    """
    Stage 2: Validate image dimensions and structural properties
    against the requirements for the selected diagnostic module.
    """
    config = DOMAIN_CONFIG.get(disease_type.lower())
    if not config:
        raise ImageValidationError(f"Unknown diagnostic category: {disease_type}")

    # Anemia module strictly expects a valid Complete Blood Count (CBC) CSV file
    if "image" not in config.get("file_types", []):
        ext = os.path.splitext(file_path)[1].lower()
        if ext in [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp", ".svg"]:
            raise DomainValidationError(
                "Wrong file category! The Anemia module expects a Complete Blood Count (CBC) CSV dataset, "
                "not a medical scan image. Please upload a .csv file or switch to Dementia, Breast Cancer, or Malaria."
            )
        if ext != ".csv":
            raise DomainValidationError(
                "Invalid file format! The Anemia module only accepts .csv laboratory datasets containing "
                "Complete Blood Count (CBC) parameters (e.g., Hemoglobin, MCH, MCHC, MCV)."
            )
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = [ln.strip() for ln in f.read().splitlines() if ln.strip()]
            if len(lines) < 2:
                raise DomainValidationError(
                    "Invalid CSV file! The uploaded CSV must contain a header row and at least one patient CBC data row."
                )
            headers = [h.strip().lower().strip("'\"") for h in lines[0].split(",")]
            cbc_terms = [
                "hemoglobin", "haemoglobin", "hb", "hgb",
                "mch", "mchc", "mcv", "rbc", "pcv", "hematocrit",
                "haematocrit", "wbc", "platelet", "ferritin", "gender", "sex", "anemia"
            ]
            matched = [h for h in headers if any(t == h or t in h for t in cbc_terms)]
            if len(headers) < 2 or len(matched) < 2:
                raise DomainValidationError(
                    "Wrong CSV dataset! The uploaded file does not contain Complete Blood Count (CBC) columns "
                    "such as Hemoglobin, MCH, MCHC, or MCV."
                )
            hb_idx = next((i for i, h in enumerate(headers) if "hemo" in h or "haemo" in h or h in ("hb", "hgb")), -1)
            if hb_idx >= 0:
                vals = [v.strip().strip("'\"") for v in lines[1].split(",")]
                if hb_idx < len(vals) and vals[hb_idx] != "":
                    hb_val = float(vals[hb_idx])
                    if hb_val < 1.0 or hb_val > 25.0:
                        raise DomainValidationError(
                            f"Invalid Hemoglobin value ({vals[hb_idx]}). Expected between 1.0 and 25.0 g/dL."
                        )
        except DomainValidationError:
            raise
        except Exception as e:
            raise DomainValidationError(f"Unable to parse the uploaded CBC CSV dataset: {e}")
        return {"validation": "tabular", "status": "passed"}

    # For image-based modules
    meta = validate_image_integrity(file_path)

    min_dim = config.get("min_dimension", 32)
    max_dim = config.get("max_dimension", 8192)

    if meta["width"] < min_dim or meta["height"] < min_dim:
        raise ImageValidationError(
            f"Image is too small ({meta['width']}×{meta['height']}). "
            f"Minimum required dimension is {min_dim}×{min_dim} pixels for medical analysis."
        )

    if meta["width"] > max_dim or meta["height"] > max_dim:
        raise ImageValidationError(
            f"Image is too large ({meta['width']}×{meta['height']}). "
            f"Maximum supported dimension is {max_dim}×{max_dim} pixels."
        )

    # Check aspect ratio: medical scans are near-square tiles or standard 4:3 crops (0.65 - 1.55)
    # Slides, banners, and screenshots are widescreen 16:9 (ratio 1.78) or extreme aspect ratios
    aspect_ratio = max(meta["width"], meta["height"]) / max(min(meta["width"], meta["height"]), 1)
    if aspect_ratio > 1.62:
        raise DomainValidationError(
            f"You should upload clear or correct image. The uploaded image dimensions ({meta['width']}×{meta['height']}, aspect ratio {aspect_ratio:.2f}) "
            f"resemble a presentation slide, diagram, or screen capture rather than a diagnostic medical scan."
        )

    return meta


def validate_domain_heuristics(file_path: str, disease_type: str) -> dict:
    """
    Stage 3: Lightweight statistical heuristics to detect obviously
    non-medical images (landscapes, selfies, screenshots, etc.)
    
    This is NOT a clinical validator. It catches obvious mismatches
    like uploading a vacation photo for an MRI scan analysis.
    
    Uses:
    - Color saturation analysis (medical images tend to be lower saturation)
    - Edge density (medical images have characteristic structure)
    - Entropy analysis (natural photos vs medical scans differ)
    """
    config = DOMAIN_CONFIG.get(disease_type.lower())
    if not config or "image" not in config.get("file_types", []):
        return {"domain_check": "skipped", "reason": "non-image module"}

    try:
        with Image.open(file_path) as img:
            img_rgb = img.convert("RGB")
            img_resized = img_rgb.resize((128, 128), Image.Resampling.LANCZOS)
            img_array = np.array(img_resized, dtype=np.float32)

            # --- Color Saturation Check ---
            # Convert to HSV-like space to measure saturation
            r, g, b = img_array[:, :, 0], img_array[:, :, 1], img_array[:, :, 2]
            max_c = np.maximum(np.maximum(r, g), b)
            min_c = np.minimum(np.minimum(r, g), b)
            chroma = max_c - min_c

            # Average saturation ratio
            with np.errstate(divide='ignore', invalid='ignore'):
                saturation = np.where(max_c > 0, chroma / max_c, 0)
            avg_saturation = float(np.mean(saturation))

            # --- Edge Density Check ---
            # Simple Sobel-like edge detection on grayscale
            gray = np.mean(img_array, axis=2)
            # Horizontal and vertical gradients
            gx = np.abs(np.diff(gray, axis=1))
            gy = np.abs(np.diff(gray, axis=0))
            edge_density = float(
                (np.mean(gx > 30) + np.mean(gy > 30)) / 2
            )

            # --- Entropy Check ---
            # Higher entropy = more complex/random, lower = more uniform
            gray_uint8 = (gray / 255.0 * 255).astype(np.uint8) if gray.max() > 1 else (gray * 255).astype(np.uint8)
            hist, _ = np.histogram(gray_uint8.flatten(), bins=256, range=(0, 256))
            hist = hist / hist.sum()
            hist = hist[hist > 0]
            entropy = float(-np.sum(hist * np.log2(hist)))

            # --- Uniformity Check ---
            # Pure solid color / blank images
            std_dev = float(np.std(img_array))

            logger.info(
                f"Domain validation [{disease_type}]: "
                f"saturation={avg_saturation:.3f}, edges={edge_density:.3f}, "
                f"entropy={entropy:.2f}, std={std_dev:.1f}"
            )

            # ----- Decision Logic -----
            
            validation_warnings = []

            # Reject blank/solid color images
            if std_dev < 5.0:
                raise DomainValidationError(
                    "The uploaded image appears to be blank or a solid color. "
                    "Please upload an actual medical scan image."
                )

            # Reject extremely low-information images
            if entropy < 2.0:
                raise DomainValidationError(
                    "You should upload clear or correct image. The uploaded file has very little diagnostic information "
                    "and does not appear to be a valid medical scan."
                )

            # --- Synthetic Slide / Diagram Flat Color Check ---
            # Digital slides (PowerPoint, Canva, Figma) usually have a single flat background color
            # occupying 40%+ of the image with non-zero saturation (e.g. solid navy blue, bright cyan, solid orange).
            quantized = (img_array.reshape(-1, 3) // 16).astype(int)
            quant_keys = quantized[:, 0] * 256 + quantized[:, 1] * 16 + quantized[:, 2]
            _, counts = np.unique(quant_keys, return_counts=True)
            top1_ratio = float(np.max(counts) / len(quant_keys))
            if top1_ratio > 0.40 and avg_saturation > 0.12:
                raise DomainValidationError(
                    "You should upload clear or correct image. The uploaded file contains large synthetic solid color blocks "
                    "characteristic of a presentation slide or diagram rather than a diagnostic medical scan."
                )

            # --- Staining / Hue Distribution ---
            # Stained pathology tissue (H&E for breast histopathology, Giemsa for malaria) is predominantly pink/purple/violet.
            hsv = np.array(img_resized.convert("HSV"))
            hues = hsv[:, :, 0]
            sat_mask = hsv[:, :, 1] > 30
            pink_purple_ratio = float(np.mean(((hues >= 190) | (hues <= 25)) & sat_mask))
            color_diff = float(np.mean(np.abs(r - g) + np.abs(g - b) + np.abs(b - r)))

            # For dementia (MRI) — reject colorful images, breast cancer scans, or non-MRI scans
            if disease_type.lower() == "dementia":
                # Check 1: Saturated color / stained tissue (e.g. breast cancer histopathology)
                if avg_saturation > 0.15:
                    raise DomainValidationError(
                        "You should upload clear or correct image. The uploaded image does not appear to be a grayscale brain MRI scan."
                    )

                # Check 2: Corner darkness and background ratio
                # Brain MRIs are centered head scans with dark background around the skull
                corners = [
                    np.mean(gray[:16, :16]),
                    np.mean(gray[:16, -16:]),
                    np.mean(gray[-16:, :16]),
                    np.mean(gray[-16:, -16:])
                ]
                corners_mean = float(np.mean(corners))
                dark_ratio = float(np.mean(gray < 35))

                # Check 3: Bilateral brain symmetry
                left_half = gray[:, :64]
                right_flipped = np.fliplr(gray[:, 64:])
                try:
                    left_std = np.std(left_half)
                    right_std = np.std(right_flipped)
                    if left_std > 0 and right_std > 0:
                        corr = float(np.corrcoef(left_half.flatten(), right_flipped.flatten())[0, 1])
                    else:
                        corr = 0.0
                except Exception:
                    corr = 0.0

                # Check 3b: Outer border darkness & centered head anatomy
                border_pixels = np.concatenate([
                    gray[:8, :].flatten(), gray[-8:, :].flatten(),
                    gray[:, :8].flatten(), gray[:, -8:].flatten()
                ])
                border_dark_ratio = float(np.mean(border_pixels < 35))
                center_mean = float(np.mean(gray[32:96, 32:96]))

                # Check 4: Reject stained tissue, breast ultrasounds, and non-MRI images
                if pink_purple_ratio > 0.04:
                    raise DomainValidationError(
                        "Wrong image category! The uploaded image contains pink/purple tissue staining typical of a breast cancer histopathology or malaria blood smear scan rather than a brain MRI."
                    )

                tb_dark_ratio = float(np.mean(np.concatenate([gray[:8, :].flatten(), gray[-8:, :].flatten()]) < 35))
                lr_dark_ratio = float(np.mean(np.concatenate([gray[:, :8].flatten(), gray[:, -8:].flatten()]) < 35))
                if (
                    border_dark_ratio < 0.35
                    or tb_dark_ratio < 0.30
                    or lr_dark_ratio < 0.30
                    or corners_mean > 45.0
                    or dark_ratio < 0.10
                    or center_mean < corners_mean + 25.0
                    or std_dev < 28.0
                    or corr < 0.15
                ):
                    is_breast_cancer = False
                    try:
                        from app.ai.breast_cancer.predictor import predict_breast_cancer
                        bc_res = predict_breast_cancer(file_path)
                        if bc_res and bc_res.get("confidence", 0) > 65.0:
                            is_breast_cancer = True
                    except Exception:
                        pass

                    if is_breast_cancer:
                        raise DomainValidationError(
                            "You should upload clear or correct image. The uploaded image appears to be a breast cancer ultrasound scan rather than a brain MRI."
                        )
                    else:
                        raise DomainValidationError(
                            "You should upload clear or correct image. The uploaded file does not appear to be a valid brain MRI scan."
                        )

            # For Breast Cancer (Ultrasound or Histopathology)
            elif disease_type.lower() == "breast_cancer":
                bc_corners = [np.mean(gray[:16, :16]), np.mean(gray[:16, -16:]), np.mean(gray[-16:, :16]), np.mean(gray[-16:, -16:])]
                bc_border = np.concatenate([gray[:8, :].flatten(), gray[-8:, :].flatten(), gray[:, :8].flatten(), gray[:, -8:].flatten()])
                bc_border_dark = float(np.mean(bc_border < 35))
                bc_center = float(np.mean(gray[32:96, 32:96]))
                bc_dark = float(np.mean(gray < 35))
                lh_b, rh_b = gray[:, :64], np.fliplr(gray[:, 64:])
                bc_corr = float(np.corrcoef(lh_b.flatten(), rh_b.flatten())[0, 1]) if (np.std(lh_b) > 0 and np.std(rh_b) > 0) else 0.0
                bc_tb_dark = float(np.mean(np.concatenate([gray[:8, :].flatten(), gray[-8:, :].flatten()]) < 35))
                bc_lr_dark = float(np.mean(np.concatenate([gray[:, :8].flatten(), gray[:, -8:].flatten()]) < 35))
                if (
                    avg_saturation <= 0.12
                    and pink_purple_ratio <= 0.04
                    and bc_border_dark >= 0.35
                    and bc_tb_dark >= 0.30
                    and bc_lr_dark >= 0.30
                    and float(np.mean(bc_corners)) <= 45.0
                    and bc_dark >= 0.10
                    and bc_center >= float(np.mean(bc_corners)) + 25.0
                    and std_dev >= 28.0
                    and bc_corr >= 0.15
                ):
                    raise DomainValidationError(
                        "Wrong image category! The uploaded image appears to be a brain MRI (Dementia) scan rather than a breast ultrasound or histopathology image."
                    )

                # Ultrasound: B-mode acoustic sonogram (grayscale, color_diff < 30)
                # Histopathology: H&E stained micrograph (pink/purple tissue, pink_purple_ratio > 0.12, avg_sat > 0.20)
                is_ultrasound = (color_diff < 30.0 and avg_saturation < 0.20)
                is_histopathology = (pink_purple_ratio > 0.12 and avg_saturation > 0.20)
                if not (is_ultrasound or is_histopathology):
                    raise DomainValidationError(
                        "You should upload clear or correct image. The Breast Cancer screening module expects a grayscale "
                        "breast ultrasound sonogram or stained histopathology scan. The uploaded image appears to be a presentation slide, digital graphic, or non-medical photo."
                    )
                    
            # For Malaria (Blood Smear) - reject Brain MRI / grayscale ultrasound and require Giemsa staining
            elif disease_type.lower() == "malaria":
                m_corners = [np.mean(gray[:16, :16]), np.mean(gray[:16, -16:]), np.mean(gray[-16:, :16]), np.mean(gray[-16:, -16:])]
                m_border_dark = float(np.mean(np.concatenate([gray[:8, :].flatten(), gray[-8:, :].flatten(), gray[:, :8].flatten(), gray[:, -8:].flatten()]) < 35))
                m_tb_dark = float(np.mean(np.concatenate([gray[:8, :].flatten(), gray[-8:, :].flatten()]) < 35))
                m_lr_dark = float(np.mean(np.concatenate([gray[:, :8].flatten(), gray[:, -8:].flatten()]) < 35))
                m_center = float(np.mean(gray[32:96, 32:96]))
                m_dark = float(np.mean(gray < 35))
                lh_m, rh_m = gray[:, :64], np.fliplr(gray[:, 64:])
                m_corr = float(np.corrcoef(lh_m.flatten(), rh_m.flatten())[0, 1]) if (np.std(lh_m) > 0 and np.std(rh_m) > 0) else 0.0
                if (
                    avg_saturation <= 0.12
                    and pink_purple_ratio <= 0.04
                    and m_border_dark >= 0.35
                    and m_tb_dark >= 0.30
                    and m_lr_dark >= 0.30
                    and float(np.mean(m_corners)) <= 45.0
                    and m_dark >= 0.10
                    and m_center >= float(np.mean(m_corners)) + 25.0
                    and std_dev >= 28.0
                    and m_corr >= 0.15
                ):
                    raise DomainValidationError(
                        "Wrong image category! The uploaded image appears to be a Brain MRI (Dementia) scan rather than a Giemsa-stained Malaria blood smear microscopy image."
                    )
                if avg_saturation < 0.12 and color_diff < 25.0:
                    raise DomainValidationError(
                        "Wrong image category! The uploaded image is grayscale (e.g., an Ultrasound or MRI scan) rather than a Giemsa-stained Malaria blood smear microscopy image."
                    )
                if pink_purple_ratio < 0.12 or avg_saturation < 0.18:
                    raise DomainValidationError(
                        "Wrong image category! The Malaria screening module expects a Giemsa-stained "
                        "blood-smear microscopy image. The uploaded image lacks the cellular stain characteristics of a thin blood smear."
                    )

            # General: reject images with unnaturally high saturation + low edges
            # (typical of cartoon/illustration/screenshot images)
            if avg_saturation > 0.6 and edge_density < 0.03:
                raise DomainValidationError(
                    "You should upload clear or correct image. The uploaded image does not appear to be a medical scan. "
                    "It may be a screenshot, digital illustration, or non-medical photograph."
                )

            # General: reject very high saturation natural photos
            if avg_saturation > 0.45 and entropy > 6.5:
                validation_warnings.append(
                    "Image has high color saturation unusual for medical imaging."
                )

            return {
                "domain_check": "passed",
                "saturation": avg_saturation,
                "edge_density": edge_density,
                "entropy": entropy,
                "std_dev": std_dev,
                "warnings": validation_warnings,
            }

    except DomainValidationError:
        raise
    except Exception as e:
        logger.warning(f"Domain heuristics check failed (non-fatal): {e}")
        # Don't block on heuristic failures — let the model attempt
        return {"domain_check": "warning", "reason": str(e)}


def validate_upload(file_path: str, disease_type: str) -> dict:
    """
    Master validation function. Runs all stages in order.
    Returns validation metadata on success.
    Raises ImageValidationError or DomainValidationError on failure.
    """
    logger.info(f"Starting upload validation: category={disease_type}, file={file_path}")

    # Stage 1 & 2: Structural validation
    structure_meta = validate_image_structure(file_path, disease_type)

    # Stage 3: Domain heuristics (only for image modules)
    domain_meta = validate_domain_heuristics(file_path, disease_type)

    result = {
        "validation_status": "passed",
        "structure": structure_meta,
        "domain": domain_meta,
    }

    logger.info(f"Upload validation passed for {disease_type}: {file_path}")
    return result

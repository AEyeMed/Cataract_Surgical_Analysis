import cv2
import numpy as np
from ultralytics import YOLO
from .instrument_tracker import find_instrument_tip

def mock_yolo_inference(image, models):
    """
    Performs YOLO inference on an image to detect pupil and surgical instruments.

    Args:
        image (np.ndarray): The input image.
        model: The YOLO model object.

    Returns:
        dict: A dictionary containing the segmentation masks and other results.
    """
    img = image
    if img is None:
        raise ValueError("Could not load image")

    for model_name, model in models.items():
        if model_name == 'phase':
            phase_results = process_phase_detection(img, model)
        elif model_name == 'incision':
            incision_results = process_incision_segmentation(img, model)
        elif model_name == 'tools':
            tools_results = process_tools_segmentation(img, model)
        
    combined_results = {
        **phase_results,
        **incision_results,
        **tools_results
    }
    return combined_results
    
def process_phase_detection(image, model):
    CONFIDENCE_THRESHOLD = 0.5 
    img = image.copy()
    phase_results = {}
    results = model(img)
    class_names = model.names
    original_h, original_w = img.shape[:2]

            # Check if we got valid results
    if results and len(results) > 0:
        probs = results[0].probs  # Classification probabilities
        confidence = float(probs.top1conf)
        if confidence >= CONFIDENCE_THRESHOLD:
            class_id = probs.top1
            label = class_names[class_id]
            phase_results['phase'] = label
            phase_results['phase_confidence'] = confidence
    
    return phase_results

def process_incision_segmentation(image, model):
# names:
#   0: Lateral_incision
#   1: Main_incision
#   2: Pupil
    img = image.copy()
    results = model(img)
    original_h, original_w = img.shape[:2]

    tip = None
    refined_radius = None
    masks_results = {}
    
    for result in results:
        if result.masks is None:
            continue

        boxes = result.boxes
        masks = result.masks.data.cpu().numpy()
        class_ids = boxes.cls.cpu().numpy().astype(int)
        confidences = boxes.conf.cpu().numpy()
        
        eye_center = None
        for i, cls_id in enumerate(class_ids):
            if cls_id == 2:  # pupil
                x0, y0, x1, y1 = boxes.xyxy[i].cpu().numpy()
                eye_center = ((x0 + x1) / 2, (y0 + y1) / 2)
                
                mask_resized = cv2.resize(masks[i], (original_w, original_h), interpolation=cv2.INTER_NEAREST)
                binary_mask = (mask_resized > 0.5).astype(np.uint8)
                masks_results['pupil'] = binary_mask
                masks_results['pupil_center'] = eye_center
                masks_results['pupil_radius'] = int(np.sqrt(np.sum(binary_mask)/np.pi))
                masks_results['pupil_confidence'] = float(confidences[i])
                break

        if eye_center is None:
            eye_center = (original_w // 2, original_h // 2)
        masks_results['eye_center'] = eye_center


        # Initialize tracking variable
        last_cls_id = None

        for i, (mask, cls_id, conf) in enumerate(zip(masks, class_ids, confidences)):
            if cls_id not in (0, 1):
                continue

            mask_resized = cv2.resize(mask, (original_w, original_h), interpolation=cv2.INTER_NEAREST)
            binary_mask = (mask_resized > 0.5).astype(np.uint8)

            # Check if this cls_id is same as the last valid one
            if last_cls_id is not None and cls_id == last_cls_id:
                # Same class as previous → use mask center to decide lateral vs main
                # Find coordinates of non-zero pixels
                coords = np.column_stack(np.where(binary_mask > 0))
                if coords.size == 0:
                    # Skip empty mask
                    continue
                # x-coordinates are in coords[:, 1] (since shape is [y, x])
                center_x = np.mean(coords[:, 1])
                mid_x = original_w / 2

                if center_x < mid_x and center_x < eye_center[0]:
                    # Left side → lateral incision
                    masks_results['lateral_incision'] = binary_mask
                    masks_results['instrument_confidence'] = float(conf)
                    current_assigned_id = 0
                elif center_x > mid_x and center_x > eye_center[0]:
                    # Right side → main incision
                    masks_results['main_incision'] = binary_mask
                    masks_results['instrument_confidence'] = float(conf)
                    current_assigned_id = 1
            else:
                coords = np.column_stack(np.where(binary_mask > 0))
                if coords.size == 0:
                    # Skip empty mask
                    continue
                # x-coordinates are in coords[:, 1] (since shape is [y, x])
                center_x = np.mean(coords[:, 1])
                
                # Different class or first detection → use cls_id directly
                if cls_id == 1 and center_x > eye_center[0]:
                    masks_results['main_incision'] = binary_mask
                    masks_results['instrument_confidence'] = float(conf)
                elif cls_id == 0 and center_x < eye_center[0]:
                    masks_results['lateral_incision'] = binary_mask
                    masks_results['instrument_confidence'] = float(conf)
                current_assigned_id = cls_id

            # Update last_cls_id to the effective class used (for next iteration)
            last_cls_id = current_assigned_id

            # tip, refined_radius = find_instrument_tip(binary_mask, eye_center)
            # if tip:
            #     masks_results['tip'] = tip
            #     masks_results['tip_radius'] = refined_radius
            # else:
            #     masks_results['tip'] = None
            #     masks_results['tip_radius'] = None

    return masks_results

def process_tools_segmentation(image, model):
#     names:
#   0: Lens
#   1: Phacoemulsification Tip
#   2: Pupil
#   3: Cornea
#   4: Slit Knife
#   5: Gauge
#   6: Lens Injector
#   7: Incision Knife
#   8: Katena Forceps
#   9: Capsulorhexis Forceps
#   10: Capsulorhexis Cystotome
#   11: Spatula
#   12: Irrigation-Aspiration

    img = image.copy()
    results = model(img)
    original_h, original_w = img.shape[:2]

    tip = None
    refined_radius = None
    masks_results = {}
    masks_results['tools_tip'] = {}
    class_names = model.names
    masks_results['tools_tip']['class_names'] = class_names
    # print(class_names,' xxxx')
    for result in results:
        if result.masks is None:
            continue

        boxes = result.boxes
        masks = result.masks.data.cpu().numpy()
        
        
        class_ids = boxes.cls.cpu().numpy().astype(int)
        confidences = boxes.conf.cpu().numpy()
        
        eye_center = None
        for i, cls_id in enumerate(class_ids):
            if cls_id == 2:  # pupil
                x0, y0, x1, y1 = boxes.xyxy[i].cpu().numpy()
                eye_center = ((x0 + x1) / 2, (y0 + y1) / 2)
                
                mask_resized = cv2.resize(masks[i], (original_w, original_h), interpolation=cv2.INTER_NEAREST)
                binary_mask = (mask_resized > 0.5).astype(np.uint8)
                masks_results['pupil'] = binary_mask
                masks_results['pupil_center'] = eye_center
                masks_results['pupil_radius'] = int(np.sqrt(np.sum(binary_mask)/np.pi))
                masks_results['pupil_confidence'] = float(confidences[i])
                break

        if eye_center is None:
            eye_center = (original_w // 2, original_h // 2)
        masks_results['eye_center'] = eye_center


        for i, (mask, cls_id, conf) in enumerate(zip(masks, class_ids, confidences)):
            # if cls_id not in (0, 1):
            #     continue
            if cls_id in [2]:
                continue
            mask_resized = cv2.resize(mask, (original_w, original_h), interpolation=cv2.INTER_NEAREST)
            binary_mask = (mask_resized > 0.5).astype(np.uint8)
            masks_results[class_names[cls_id]] = binary_mask

            
            if cls_id == 1:
                tip, refined_radius = find_instrument_tip(binary_mask, eye_center)
                if tip:
                    masks_results['tip'] = tip
                    masks_results['tip_radius'] = refined_radius
                else:
                    masks_results['tip'] = None
                    masks_results['tip_radius'] = None
            
            if cls_id not in [0,2,3]:
                tip, refined_radius = find_instrument_tip(binary_mask, eye_center)
                if tip:
                    masks_results['tools_tip'][class_names[cls_id]] = tip
                else:
                    masks_results['tools_tip'][class_names[cls_id]] = None
                    
    return masks_results

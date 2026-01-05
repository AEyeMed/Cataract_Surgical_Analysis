from ultralytics import YOLO,solutions
import cv2 
import numpy as np
# Load a model
# model = YOLO('runs/segment/train2/weights/best.pt')  # load a pretrained model (recommended for training)
# model = YOLO('yolo11x-seg.pt')
model = YOLO('runs/segment/train13/weights/best.pt')

# # Train the model
# results = model.train(data='cataractZOC.yaml', batch=32, workers=8, epochs=50, imgsz=640,device=[0, 1])
results = model.train(data='cataractZOCAllTools.yaml', batch=32, workers=8, epochs=150, imgsz=640,device=[0, 1])



# For object counting with heatmap, you can pass region points.
# region_points = [(20, 400), (1080, 400)]                                      # line points
# region_points = [(20, 400), (1080, 400), (1080, 360), (20, 360)]              # rectangle region
# region_points = [(20, 400), (1080, 400), (1080, 360), (20, 360), (20, 400)]   # polygon points

# # Initialize heatmap object
# heatmap = solutions.Heatmap(
#     show=True,  # display the output
#     model="yolo11n.pt",  # path to the YOLO11 model file
#     colormap=cv2.COLORMAP_PARULA,  # colormap of heatmap
#     # region=region_points,  # object counting with heatmaps, you can pass region_points
#     # classes=[0, 2],  # generate heatmap for specific classes i.e person and car.
# )






# # # # infer
# img = cv2.imread('imgPrime_FULL_01-013_W0_OD_21.png')
# # print(img.shape)
# # cv2.imshow('img',img)
# # # cv2.waitKey(0)
# # results = model.predict(source=img)
# results = heatmap(img)
# # print(results)  # access the output

# # classes_names = results[0].names
# # img = np.copy(results[0].orig_img)
# # b_mask = np.zeros(img.shape[:2],dtype=np.uint8)
# # print(classes_names)
# # ## {0: 'background', 1: 'IRF', 2: 'HRF', 3: 'FAVF', 4: 'IRH', 5: 'SHRM', 6: 'PAVF', 7: 'EZ', 8: 'SRF', 9: 'DRT_ME', 10: 'Hemorrhage'}
# # target = 1
# # for box,mask in zip(results[0].boxes,results[0].masks):
# #     # print(box.cls)
# #     if box.cls == target:

# #         contour = mask.xy[0].astype(np.int32).reshape(-1, 1, 2)
# #         cv2.drawContours(b_mask, [contour], -1, (255, 255, 255), cv2.FILLED)
# #         mask3ch = np.zeros(img.shape,dtype=np.uint8)
# #         mask3ch[:,:,1] = b_mask
# #         # mask3ch = cv2.cvtColor(b_mask, cv2.COLOR_GRAY2BGR)
# #         # isolated = cv2.bitwise_and(mask3ch, img)
# #         blended = cv2.addWeighted(img, 0.7, mask3ch, 0.3, 0) 
# #         print(blended.shape)
# #         cv2.imshow('blended', blended)
# #         cv2.waitKey(0)

# #         # results[0].plot()
# #         # results[0].show()
# #         # results[0].save('rvegf.png')
# #         # break

# #     # if mask.cls == 1:
# #     #     cx,cy = box.xywhn[0],box.xywhn[1]

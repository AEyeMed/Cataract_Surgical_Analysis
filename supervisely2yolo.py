import supervisely as sly
# Project path
# sly.convert.to_yolo("inputs/Catract/Images-and-Supervisely-Annotations", dest_dir="inputs/Catract/yolo")
# Project object
# sly.convert.to_yolo(project, dest_dir="./result_yolo")
# # or Dataset object
# sly.convert.to_yolo(dataset, dest_dir="./result_yolo", meta=project.meta)
project_fs = sly.Project("inputs/Catract/Images-and-Supervisely-Annotations", sly.OpenMode.READ)
project_fs.to_yolo("inputs/Catract/yolo", task_type="segment")


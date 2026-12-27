import cv2


def list_available_cameras():
    available_cameras = []
    for index in range(30):
        cap = cv2.VideoCapture(index)
        if not cap.isOpened():
            cap.release()
            continue
        ret, frame = cap.read()
        if ret:
            available_cameras.append(index)
            print(f"检测到可用摄像头：索引 {index}")
            cv2.imwrite(f"cam_test_{index:03d}.jpg", frame)
        cap.release()
    return available_cameras


cameras = list_available_cameras()
if cameras:
    print(f"可用的摄像头索引: {cameras}")
else:
    print("没有找到可用的摄像头。")

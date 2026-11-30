"""Isolated camera process; it never has access to desktop input."""
import queue
import time


def put_latest(output,packet):
    try:
        output.put_nowait(packet)
    except queue.Full:
        try: output.get_nowait()
        except queue.Empty: pass
        try: output.put_nowait(packet)
        except queue.Full: pass


def track(output,stop,camera_index,model_path):
    cap = None
    try:
        import cv2
        import mediapipe as mp
        import numpy as np
        cap = cv2.VideoCapture(camera_index,cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap.release()
            cap = cv2.VideoCapture(camera_index,cv2.CAP_MSMF)
        if not cap.isOpened():
            raise RuntimeError('Cannot open camera. Check camera permissions or try another camera index.')
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
        cap.set(cv2.CAP_PROP_FPS,30)
        opts = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=model_path),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,num_hands=2,
            min_hand_detection_confidence=.65,min_hand_presence_confidence=.65,
            min_tracking_confidence=.65)
        stamp = 0
        with mp.tasks.vision.HandLandmarker.create_from_options(opts) as detector:
            while not stop.is_set():
                ok,frame = cap.read()
                captured = time.monotonic()
                if not ok:
                    raise RuntimeError('Camera stopped delivering frames. Stop and restart the camera.')
                frame = cv2.flip(frame,1)
                rgb = np.ascontiguousarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
                stamp = max(stamp+1,int(captured*1000))
                result = detector.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb),stamp)
                hands = []
                for points,categories in zip(result.hand_landmarks,result.handedness):
                    label = categories[0].category_name if categories else 'Unknown'
                    hands.append((label,[(p.x,p.y,p.z) for p in points]))
                put_latest(output,{'kind':'frame','rgb':rgb,'hands':hands,'at':captured,
                                   'ms':(time.monotonic()-captured)*1000})
    except Exception as exc:
        put_latest(output,{'kind':'error','message':str(exc)})
    finally:
        if cap is not None:
            cap.release()

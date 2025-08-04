import cv2
import mediapipe as mp
import numpy as np
from math import hypot
import screen_brightness_control as sbc

# Try to import audio control libraries
try:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from comtypes import CLSCTX_ALL
    AUDIO_AVAILABLE = True
except ImportError as e:
    print(f"Audio control not available: {e}")
    print("Volume control will be disabled. Install: pip install pycaw six comtypes")
    AUDIO_AVAILABLE = False

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)
mp_drawing = mp.solutions.drawing_utils

# Initialize audio control only if available
if AUDIO_AVAILABLE:
    try:
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = interface.QueryInterface(IAudioEndpointVolume)
        volume_range = volume.GetVolumeRange()
        min_volume = volume_range[0]
        max_volume = volume_range[1]
        print("Audio control initialized successfully")
    except Exception as e:
        print(f"Error initializing audio control: {e}")
        AUDIO_AVAILABLE = False
else:
    volume = None
    min_volume = max_volume = 0

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Could not open video capture.")
    exit()

while True:
    success, img = cap.read()
    if not success:
        print("Error: Could not read frame from video capture.")
        break

    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    if results.multi_hand_landmarks and results.multi_handedness:
        for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
            hand_label = results.multi_handedness[i].classification[0].label
            mp_drawing.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
            index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            h, w, _ = img.shape
            thumb_pos = (int(thumb_tip.x * w), int(thumb_tip.y * h))
            index_pos = (int(index_tip.x * w), int(index_tip.y * h))

            cv2.circle(img, thumb_pos, 10, (0, 255, 0), cv2.FILLED)
            cv2.circle(img, index_pos, 10, (0, 255, 0), cv2.FILLED)
            cv2.line(img, thumb_pos, index_pos, (0, 255, 0), 3)

            distance = hypot(thumb_pos[0] - index_pos[0], thumb_pos[1] - index_pos[1])

            if hand_label == "Right" and AUDIO_AVAILABLE:
                vol = np.interp(distance, [50, 200], [min_volume, max_volume])
                try:
                    volume.SetMasterVolumeLevel(vol, None)
                except Exception as e:
                    print(f"Error setting volume: {e}")
                
                vol_bar = np.interp(distance, [50, 200], [400, 150])
                cv2.rectangle(img, (50, 150), (85, 400), (255, 0, 0), 3)
                cv2.rectangle(img, (50, int(vol_bar)), (85, 400), (255, 0, 0), cv2.FILLED)
                cv2.putText(img, f'Volume: {int(np.interp(distance, [50, 200], [0, 100]))}%', (40, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 3)
            
            elif hand_label == "Right" and not AUDIO_AVAILABLE:
                # Show volume control visualization even if audio control is not available
                vol_bar = np.interp(distance, [50, 200], [400, 150])
                cv2.rectangle(img, (50, 150), (85, 400), (255, 0, 0), 3)
                cv2.rectangle(img, (50, int(vol_bar)), (85, 400), (255, 0, 0), cv2.FILLED)
                cv2.putText(img, f'Volume: {int(np.interp(distance, [50, 200], [0, 100]))}% (Disabled)', (40, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)

            elif hand_label == "Left":
                brightness = np.interp(distance, [50, 200], [0, 100])
                try:
                    sbc.set_brightness(int(brightness))
                except Exception as e:
                    print(f"Error setting brightness: {e}")
                
                brightness_bar = np.interp(distance, [50, 200], [400, 150])
                cv2.rectangle(img, (100, 150), (135, 400), (0, 255, 0), 2)
                cv2.rectangle(img, (100, int(brightness_bar)), (135, 400), (0, 255, 0), cv2.FILLED)
                cv2.putText(img, f'Brightness: {int(brightness)}%', (90, 450), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
    
    cv2.imshow("gesture control and brightness control", img)
        
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
import cv2
import mediapipe as mp
import pyautogui
import math
import time
import sys
from threading import Thread
from pynput.mouse import Controller as MouseController, Button

# TỐI ƯU 2: Sử dụng pynput (Low-level OS API) cho chuột để loại bỏ hoàn toàn độ trễ
mouse = MouseController()
pyautogui.PAUSE = 0 
pyautogui.FAILSAFE = False

# TỐI ƯU 1: Tạo Class chạy Camera trên một Luồng (Thread) độc lập ngầm bên dưới
class WebcamVideoStream:
    def __init__(self, src=0, w=640, h=480):
        self.stream = cv2.VideoCapture(src)
        self.stream.set(cv2.CAP_PROP_FRAME_WIDTH, w)
        self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
        self.stream.set(cv2.CAP_PROP_FPS, 60)
        (self.grabbed, self.frame) = self.stream.read()
        self.stopped = False
        self.frame_id = 0 # BỔ SUNG: ID của khung hình để đồng bộ

    def start(self):
        Thread(target=self.update, args=(), daemon=True).start()
        return self

    def update(self):
        while True:
            if self.stopped:
                self.stream.release()
                return
            (self.grabbed, self.frame) = self.stream.read()
            self.frame_id += 1 # Đánh dấu đã có khung hình mới

    def read(self):
        return self.grabbed, self.frame

    def stop(self):
        self.stopped = True

def main():
    # =================================================================
    # THÔNG SỐ ĐIỀU KHIỂN & GIAO DIỆN
    # =================================================================
    SHOW_WINDOW = False         # True: Hiện Camera | False: Chạy ngầm
    
    SENSITIVITY = 5.5          
    SCROLL_SPEED = 110         
    EMA_ALPHA = 0.2            
    DEADZONE = 3             
    LEFT_HAND_STRICTNESS = 0.2 
    # =================================================================

    wCam, hCam = 640, 480
    wScr, hScr = pyautogui.size()

    prev_raw_x, prev_raw_y = None, None
    curr_mouse_x, curr_mouse_y = pyautogui.position()
    target_mouse_x, target_mouse_y = curr_mouse_x, curr_mouse_y

    is_dragging = False
    thumb_clicked = middle_clicked = pinky_clicked = False
    alt_held = tab_clicked = False
    ctrl_held = c_pressed = v_pressed = a_pressed = z_pressed = False
    space_pressed = right_pressed = left_pressed = False
    back_pressed = False

    vol_up_start = vol_down_start = back_start_time = vol_last_tick = 0
    active_hand_count = hand_state_start_time = 0

    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    
    # Khởi động luồng Camera ngầm
    vs = WebcamVideoStream(src=0, w=wCam, h=hCam).start()
    time.sleep(1.0) 

    pTime = 0 
    prev_frame_id = 0 # Biến lưu ID khung hình trước đó

    def get_finger_states(lm, is_action_hand=False):
        ups = []
        dx_palm = lm[0][1] - lm[9][1]
        dy_palm = lm[0][2] - lm[9][2]
        palm_ref_sq = dx_palm**2 + dy_palm**2 
        palm_ref_y = (palm_ref_sq ** 0.5)     
        
        strictness = LEFT_HAND_STRICTNESS if is_action_hand else 0.0
        
        for tip, pip in zip([8, 12, 16, 20], [6, 10, 14, 18]):
            ups.append(lm[tip][2] < lm[pip][2] - (palm_ref_y * strictness))
            
        dx_thumb = lm[4][1] - lm[17][1]
        dy_thumb = lm[4][2] - lm[17][2]
        thumb_dist_sq = dx_thumb**2 + dy_thumb**2 
        
        threshold = 0.7 + strictness * 0.5
        thumb_up = thumb_dist_sq > (palm_ref_sq * (threshold**2)) 
        
        return [thumb_up] + ups

    # Hạ min_tracking_confidence xuống 0.5 để giảm tải thuật toán
    with mp_hands.Hands(model_complexity=0, min_detection_confidence=0.7, min_tracking_confidence=0.5, max_num_hands=2) as hands:
        try:
            while True:
                # TỐI ƯU CỰC ĐỘ: Chống quá tải CPU
                # Nếu camera chưa có khung hình MỚI, bắt CPU đi ngủ 5ms
                if vs.frame_id == prev_frame_id:
                    time.sleep(0.005) 
                    continue
                
                prev_frame_id = vs.frame_id # Cập nhật ID khung hình
                success, image = vs.read()
                if not success: continue
                
                image = cv2.flip(image, 1)
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                image_rgb.flags.writeable = False 
                results = hands.process(image_rgb)
                image_rgb.flags.writeable = True 

                current_num_hands = len(results.multi_hand_landmarks) if results.multi_hand_landmarks else 0
                
                if current_num_hands != active_hand_count:
                    active_hand_count = current_num_hands
                    hand_state_start_time = time.time()
                    
                    prev_raw_x = prev_raw_y = None
                    vol_up_start = vol_down_start = back_start_time = 0
                    if is_dragging: 
                        mouse.release(Button.left)
                        is_dragging = False

                is_alt_tab_gesture_active = False
                is_ctrl_mode_active = False

                # =================================================================
                # TRƯỜNG HỢP 1: CHỈ CÓ 1 TAY
                # =================================================================
                if active_hand_count == 1:
                    elapsed_state_time = time.time() - hand_state_start_time
                    
                    if elapsed_state_time < 1.5:
                        if SHOW_WINDOW: cv2.putText(image, f"1 HAND: Wait {1.5 - elapsed_state_time:.1f}s", (20, 50), cv2.FONT_HERSHEY_PLAIN, 2, (0, 165, 255), 2)
                    else:
                        hlm = results.multi_hand_landmarks[0]
                        if SHOW_WINDOW: mp_drawing.draw_landmarks(image, hlm, mp_hands.HAND_CONNECTIONS)
                        lm = [[id, int(l.x * wCam), int(l.y * hCam)] for id, l in enumerate(hlm.landmark)]
                        
                        f = get_finger_states(lm, is_action_hand=False) 

                        if f[1:] == [True, True, True, False]: # ALT + TAB
                            vol_up_start = vol_down_start = back_start_time = 0 
                            is_alt_tab_gesture_active = True
                            if SHOW_WINDOW: cv2.putText(image, "MODE: ALT + TAB", (20, 50), cv2.FONT_HERSHEY_PLAIN, 3, (255, 255, 0), 3)
                            if not alt_held: pyautogui.keyDown('alt'); alt_held = True
                            
                            if f[0]: 
                                if not tab_clicked: pyautogui.press('tab'); tab_clicked = True
                            else: tab_clicked = False

                        elif f == [True, True, True, False, False]: # CUỘN XUỐNG
                            vol_up_start = vol_down_start = back_start_time = 0 
                            pyautogui.scroll(-SCROLL_SPEED) 

                        elif f == [False, True, True, False, True]: # CUỘN LÊN
                            vol_up_start = vol_down_start = back_start_time = 0 
                            pyautogui.scroll(SCROLL_SPEED)  

                        elif f == [True, True, False, False, False]: # TĂNG ÂM LƯỢNG
                            vol_down_start = back_start_time = 0 
                            if vol_up_start == 0: vol_up_start = time.time()
                            if time.time() - vol_up_start >= 3.0:
                                if time.time() - vol_last_tick > 0.05:
                                    pyautogui.press('volumeup'); vol_last_tick = time.time()

                        elif f == [False, True, False, False, True]: # GIẢM ÂM LƯỢNG
                            vol_up_start = back_start_time = 0 
                            if vol_down_start == 0: vol_down_start = time.time()
                            if time.time() - vol_down_start >= 3.0:
                                if time.time() - vol_last_tick > 0.05:
                                    pyautogui.press('volumedown'); vol_last_tick = time.time()

                        elif f == [False, True, True, True, True]: # TRỞ VỀ (BACK)
                            vol_up_start = vol_down_start = 0 
                            if back_start_time == 0: back_start_time = time.time()
                            if time.time() - back_start_time >= 3.0:
                                if not back_pressed: pyautogui.press('browserback'); back_pressed = True
                        else:
                            vol_up_start = vol_down_start = back_start_time = 0 

                        if f != [False, True, True, True, True]: back_pressed = False

                # =================================================================
                # TRƯỜNG HỢP 2: CÓ ĐỦ 2 TAY
                # =================================================================
                elif active_hand_count == 2:
                    elapsed_state_time = time.time() - hand_state_start_time
                    if elapsed_state_time < 1.0:
                        if SHOW_WINDOW: cv2.putText(image, f"2 HANDS: Wait {1.0 - elapsed_state_time:.1f}s", (20, 50), cv2.FONT_HERSHEY_PLAIN, 2, (0, 165, 255), 2)
                    else:
                        vol_up_start = vol_down_start = back_start_time = 0 
                        r_hand = l_hand = None
                        for idx, h in enumerate(results.multi_handedness):
                            if h.classification[0].label == 'Right': r_hand = results.multi_hand_landmarks[idx]
                            else: l_hand = results.multi_hand_landmarks[idx]

                        if r_hand and l_hand:
                            if SHOW_WINDOW:
                                mp_drawing.draw_landmarks(image, r_hand, mp_hands.HAND_CONNECTIONS)
                                mp_drawing.draw_landmarks(image, l_hand, mp_hands.HAND_CONNECTIONS)
                            
                            r_lm = [[id, int(l.x * wCam), int(l.y * hCam)] for id, l in enumerate(r_hand.landmark)]
                            l_lm = [[id, int(l.x * wCam), int(l.y * hCam)] for id, l in enumerate(l_hand.landmark)]
                            
                            rf = get_finger_states(r_lm, is_action_hand=False) 
                            lf = get_finger_states(l_lm, is_action_hand=True) 

                            # A. CHẾ ĐỘ CTRL
                            if rf == [False, True, True, True, False]:
                                is_ctrl_mode_active = True
                                if not ctrl_held: pyautogui.keyDown('ctrl'); ctrl_held = True
                                
                                if lf == [True, True, False, False, False]: 
                                    if not v_pressed: pyautogui.press('v'); v_pressed = True
                                else: v_pressed = False
                                
                                if lf == [False, True, True, False, False]: 
                                    if not c_pressed: pyautogui.press('c'); c_pressed = True
                                else: c_pressed = False
                                
                                if lf == [False, True, True, True, False]: 
                                    if not z_pressed: pyautogui.press('z'); z_pressed = True
                                else: z_pressed = False
                                
                                if lf == [False, True, True, True, True]: 
                                    if not a_pressed: pyautogui.press('a'); a_pressed = True
                                else: a_pressed = False

                            # B. CHẾ ĐỘ ĐIỀU HƯỚNG
                            elif rf == [False, True, True, True, True]:
                                if lf == [False, True, True, True, True]:
                                    if not space_pressed: pyautogui.press('space'); space_pressed = True
                                else: space_pressed = False

                                if lf == [True, True, False, False, False]:
                                    if not right_pressed: pyautogui.press('right'); right_pressed = True
                                else: right_pressed = False

                                if lf == [False, True, True, False, False]:
                                    if not left_pressed: pyautogui.press('left'); left_pressed = True
                                else: left_pressed = False

                            # C. CHẾ ĐỘ CHUỘT
                            elif rf[1] and not rf[3] and not rf[4]: 
                                cx, cy = r_lm[8][1], r_lm[8][2]
                                if prev_raw_x is None: prev_raw_x, prev_raw_y = cx, cy
                                
                                raw_dx = cx - prev_raw_x
                                raw_dy = cy - prev_raw_y
                                
                                if (raw_dx**2 + raw_dy**2) > (DEADZONE**2):
                                    dx = raw_dx * SENSITIVITY
                                    dy = raw_dy * SENSITIVITY
                                    target_mouse_x = max(0, min(wScr, target_mouse_x + dx))
                                    target_mouse_y = max(0, min(hScr, target_mouse_y + dy))
                                
                                curr_mouse_x += EMA_ALPHA * (target_mouse_x - curr_mouse_x)
                                curr_mouse_y += EMA_ALPHA * (target_mouse_y - curr_mouse_y)
                                
                                mouse.position = (int(curr_mouse_x), int(curr_mouse_y))
                                prev_raw_x, prev_raw_y = cx, cy

                                if rf[0] and rf[2]:
                                    if lf == [True, True, False, False, False]:
                                        if not thumb_clicked: mouse.click(Button.left, 1); thumb_clicked = True
                                    elif lf == [False, True, True, False, False]:
                                        if not is_dragging: mouse.press(Button.left); is_dragging = True
                                    elif lf == [False, True, True, True, False]:
                                        if not middle_clicked: mouse.click(Button.left, 2); middle_clicked = True
                                    elif lf == [False, True, False, False, True]:
                                        if not pinky_clicked: mouse.click(Button.right, 1); pinky_clicked = True
                                        
                                if not (rf[0] and rf[2] and lf == [True, True, False, False, False]): thumb_clicked = False
                                if not (rf[0] and rf[2] and lf == [False, True, True, True, False]): middle_clicked = False
                                if not (rf[0] and rf[2] and lf == [False, True, False, False, True]): pinky_clicked = False
                                if not (rf[0] and rf[2] and lf == [False, True, True, False, False]) and is_dragging: 
                                    mouse.release(Button.left); is_dragging = False
                            else:
                                prev_raw_x = prev_raw_y = None
                                if is_dragging: mouse.release(Button.left); is_dragging = False

                else:
                    vol_up_start = vol_down_start = back_start_time = 0
                    prev_raw_x = prev_raw_y = None
                    if is_dragging: mouse.release(Button.left); is_dragging = False

                if not is_alt_tab_gesture_active and alt_held:
                    pyautogui.keyUp('alt'); alt_held = tab_clicked = False
                if not is_ctrl_mode_active and ctrl_held:
                    pyautogui.keyUp('ctrl'); ctrl_held = False

                if SHOW_WINDOW:
                    cTime = time.time()
                    fps = 1 / (cTime - pTime) if pTime != 0 else 0
                    pTime = cTime
                    cv2.putText(image, f'FPS: {int(fps)}', (20, 450), cv2.FONT_HERSHEY_PLAIN, 2, (0, 255, 0), 2)
                    cv2.imshow('AI Command Center Eco Mode', image)
                    if cv2.waitKey(1) & 0xFF == ord('q'): break
                
        finally:
            print("\n[INFO] Don dep he thong va thoat an toan...")
            if alt_held: pyautogui.keyUp('alt')
            if ctrl_held: pyautogui.keyUp('ctrl')
            if is_dragging: mouse.release(Button.left)
            vs.stop()
            cv2.destroyAllWindows()

if __name__ == "__main__":
    # TỐI ƯU 4: Bắt lỗi ngầm (Graceful Exit) để không văng chữ đỏ khi ấn Ctrl+C
    try:
        main()
    except KeyboardInterrupt:
        print("\nOFF")
        sys.exit(0)
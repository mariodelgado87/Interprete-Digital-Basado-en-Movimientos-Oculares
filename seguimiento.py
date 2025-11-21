import cv2
import threading
import time
import mediapipe as mp
import numpy as np

class EyeTracker:
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh #ref cara
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True, #puntos precisos
            min_detection_confidence=0.5, #1/2segu
            min_tracking_confidence=0.5
        )
        self.cap = None
        self.gaze_x = 0.5
        self.gaze_y = 0.5
        self.running = True
        self.camera_ready = False
        
        self.SENS_X = 1800
        self.SENS_Y = 15000
        self.alpha = 0.05   
        
        self.cursor_x_filtered = 750  
        self.cursor_y_filtered = 290  
        
        
        self.LEFT_IRIS = 468
        self.RIGHT_IRIS = 473
        
        self.LEFT_EYE = [33, 160, 158, 133, 153, 144]
        self.RIGHT_EYE = [362, 385, 387, 263, 373, 380]
        
        self.LEFT_EYE_TOP = 159
        self.LEFT_EYE_BOTTOM = 145
        self.RIGHT_EYE_TOP = 386
        self.RIGHT_EYE_BOTTOM = 374
        
       
        self.blink_threshold = 0.015  
        self.blink_callback = None   
        self.last_blink_time = 0   
        self.blink_cooldown = 0.3   
        
    def inicializar_camara(self):
        """Inicializa la cámara"""
        try:
            print("Intentando abrir la cámara...")
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            
            if not self.cap.isOpened():
                print("Reintentando sin CAP_DSHOW...")
                self.cap = cv2.VideoCapture(0)
            
            if not self.cap.isOpened():
                print("❌ Error: No se puede abrir la cámara")
                return False
            
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            ret, frame = self.cap.read()
            if not ret:
                print("❌ Error: No se puede leer de la cámara")
                return False
            
            self.camera_ready = True
            print("✓ Cámara inicializada correctamente")
            return True
            
        except Exception as e:
            print(f"❌ Excepción al inicializar cámara: {e}")
            return False
    
    def eye_center_x(self, face, indices):
        """Calcula el centro X del ojo"""
        return np.mean([face.landmark[i].x for i in indices])
    
    def eye_width(self, face, indices):
        """Calcula el ancho del ojo"""
        xs = [face.landmark[i].x for i in indices]
        return max(xs) - min(xs)
    
    def detect_blink(self, face):
        """Detecta si hay un parpadeo"""
        left_eye_top = face.landmark[self.LEFT_EYE_TOP].y
        left_eye_bottom = face.landmark[self.LEFT_EYE_BOTTOM].y
        right_eye_top = face.landmark[self.RIGHT_EYE_TOP].y
        right_eye_bottom = face.landmark[self.RIGHT_EYE_BOTTOM].y
        
        left_eye_height = abs(left_eye_bottom - left_eye_top)
        right_eye_height = abs(right_eye_bottom - right_eye_top)
        
        
        is_blinking = (left_eye_height < self.blink_threshold) or (right_eye_height < self.blink_threshold)
       
        current_time = time.time() #actua
        if is_blinking and (current_time - self.last_blink_time) > self.blink_cooldown:
            self.last_blink_time = current_time
            return True
        
        return False
    
    def calculate_gaze(self, face, frame_height, frame_width):

        try:
            iris_left = face.landmark[self.LEFT_IRIS]
            iris_right = face.landmark[self.RIGHT_IRIS]
            
            iris_y = (iris_left.y + iris_right.y) / 2
            iris_y_px = int(iris_y * frame_height) #pix
            
            y_norm = ((iris_y_px / frame_height) - 0.5) * 2
            y_norm = np.clip(y_norm, -1, 1)
            
            left_eye_center_x = self.eye_center_x(face, self.LEFT_EYE)
            right_eye_center_x = self.eye_center_x(face, self.RIGHT_EYE)
            
            left_eye_w = self.eye_width(face, self.LEFT_EYE)
            right_eye_w = self.eye_width(face, self.RIGHT_EYE)
            
            iris_x_norm_left = (iris_left.x - left_eye_center_x) / (left_eye_w / 2)
            iris_x_norm_right = (iris_right.x - right_eye_center_x) / (right_eye_w / 2)
            
            
            x_norm = (iris_x_norm_left + iris_x_norm_right) / 2.0
            x_norm = np.clip(x_norm, -1, 1)
            
        
            target_x = 750 + x_norm * self.SENS_X  
            target_y = 290 + y_norm * self.SENS_Y 
            
            
            self.cursor_x_filtered = self.alpha * target_x + (1 - self.alpha) * self.cursor_x_filtered
            self.cursor_y_filtered = self.alpha * target_y + (1 - self.alpha) * self.cursor_y_filtered
            
            self.cursor_x_filtered = np.clip(self.cursor_x_filtered, 0, 1500)
            self.cursor_y_filtered = np.clip(self.cursor_y_filtered, 0, 580)
            
            gaze_x_normalized = self.cursor_x_filtered / 1500
            gaze_y_normalized = self.cursor_y_filtered / 580
            
            return gaze_x_normalized, gaze_y_normalized
            
        except Exception as e:
            print(f"Error calculando gaze: {e}")
            return None, None
    
    def start_tracking(self, gaze_callback, blink_callback=None):
       
        if not self.inicializar_camara():
            print("No se puede iniciar el tracking sin cámara")
            return False
        
        self.blink_callback = blink_callback
            
        def track():
            frame_count = 0
            last_detection_time = time.time()
            
            while self.running and self.camera_ready:
                ret, frame = self.cap.read()
                if not ret:
                    print("⚠️ No se puede leer frame de la cámara")
                    time.sleep(0.1)
                    continue
                
                frame_count += 1
                
                # Voltear para efecto espejo
                frame = cv2.flip(frame, 1)
                h, w, _ = frame.shape
                
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.face_mesh.process(rgb_frame)
                
                if results.multi_face_landmarks:
                    last_detection_time = time.time()
                    face = results.multi_face_landmarks[0]
                    
                    # === CALCULAR POSICIÓN DE LA MIRADA ===
                    gaze_x, gaze_y = self.calculate_gaze(face, h, w)
                    
                    if gaze_x is not None and gaze_y is not None:
                        self.gaze_x = gaze_x
                        self.gaze_y = gaze_y
                        
                        if gaze_callback:
                            gaze_callback(gaze_x, gaze_y)
                        
                        if frame_count % 30 == 0:
                            print(f"✓ Tracking - Gaze: ({gaze_x:.3f}, {gaze_y:.3f})")
                    
                    # === DETECTAR PARPADEO ===
                    if self.blink_callback and self.detect_blink(face):
                        print("👁️ PARPADEO DETECTADO")
                        self.blink_callback()
                else:
                    # No se detecta rostro
                    time_since_detection = time.time() - last_detection_time
                    
                    if time_since_detection > 2.0 and frame_count % 60 == 0:
                        print("⚠️ No se detecta rostro - Centra tu cara en la cámara")
                
                time.sleep(0.03)  # ~33 FPS
        
        thread = threading.Thread(target=track, daemon=True)
        thread.start()
        print("✓ Thread de tracking iniciado")
        return True
    
    def stop(self):
        """Detiene el seguimiento"""
        self.running = False
        if self.cap is not None:
            self.cap.release()
        cv2.destroyAllWindows()
        print("✓ Tracking detenido")
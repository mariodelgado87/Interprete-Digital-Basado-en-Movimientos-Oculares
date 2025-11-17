import cv2
import threading
import time
import mediapipe as mp
class EyeTracker:
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.cap = None
        self.gaze_x = 0.5
        self.gaze_y = 0.5
        self.running = True
        self.camera_ready = False
        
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
                print("Posibles causas:")
                print("  - La cámara está en uso por otra aplicación")
                print("  - No hay cámara conectada")
                print("  - Se requieren permisos de cámara")
                return False
            
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            ret, frame = self.cap.read()
            if not ret:
                print("❌ Error: No se puede leer de la cámara")
                return False
            
            self.camera_ready = True
            print("✓ Cámara inicializada correctamente")
            print(f"  Resolución: {frame.shape[1]}x{frame.shape[0]}")
            return True
            
        except Exception as e:
            print(f"❌ Excepción al inicializar cámara: {e}")
            import traceback
            traceback.print_exc()
            return False
        
    def get_gaze_position(self, landmarks, frame_w, frame_h):
        """Calcula la posición de la mirada basándose en los landmarks del iris"""
        left_iris = [474, 475, 476, 477]
        
        iris_x = sum([landmarks[i].x for i in left_iris]) / len(left_iris)
        iris_y = sum([landmarks[i].y for i in left_iris]) / len(left_iris)
        
        gaze_x = 1 - iris_x
        gaze_y = iris_y
        
        return gaze_x, gaze_y
    
    def start_tracking(self, callback):
        """Inicia el seguimiento en un hilo separado"""
        if not self.inicializar_camara():
            print("No se puede iniciar el tracking sin cámara")
            return False
            
        def track():
            frame_count = 0
            while self.running and self.camera_ready:
                ret, frame = self.cap.read()
                if not ret:
                    print("⚠️ No se puede leer frame de la cámara")
                    time.sleep(0.1)
                    continue
                
                frame_count += 1
                
                frame = cv2.flip(frame, 1)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.face_mesh.process(rgb_frame)
                
                if results.multi_face_landmarks:
                    face_landmarks = results.multi_face_landmarks[0]
                    h, w, _ = frame.shape
                    
                    gaze_x, gaze_y = self.get_gaze_position(
                        face_landmarks.landmark, w, h
                    )
                    
                    self.gaze_x = gaze_x
                    self.gaze_y = gaze_y
                    
                    if callback:
                        callback(gaze_x, gaze_y)
                    
                    if frame_count % 30 == 0:
                        print(f"Tracking activo - Gaze: ({gaze_x:.2f}, {gaze_y:.2f})")
                else:
                    if frame_count % 60 == 0:
                        print("⚠️ No se detecta rostro en el frame")
                
                time.sleep(0.03)
        
        thread = threading.Thread(target=track, daemon=True)
        thread.start()
        print("✓ Thread de tracking iniciado")
        return True
    
    def stop(self):
        """Detiene el seguimiento"""
        self.running = False
        if self.cap is not None:
            self.cap.release()
        print("✓ Tracking detenido")

import cv2
import mediapipe as mp
import numpy as np
import time

# ----------------------------
# CONFIGURACIÓN
# ----------------------------

CURSOR_WINDOW_WIDTH = 1500
CURSOR_WINDOW_HEIGHT = 580

SENS_X = 800   # REDUCIDO: De 2000 a 800 para menos velocidad en X
SENS_Y = 15000 # REDUCIDO: De 20000 a 15000 para menos velocidad en Y (ajusta si Y estaba perfecto)

alpha = 0.15   # AUMENTADO: De 0.20 a 0.15 para más suavizado (menos velocidad percibida)

cursor_x_filtered = CURSOR_WINDOW_WIDTH // 2
cursor_y_filtered = CURSOR_WINDOW_HEIGHT // 2

# Variables para congelamiento por parpadeo
blink_threshold = 0.02
freeze_duration = 2.0
is_frozen = False
freeze_start_time = 0
frozen_x = 0
frozen_y = 0

# ----------------------------
# MEDIAPIPE
# ----------------------------

mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    static_image_mode=False,
    max_num_faces=1,
    refine_landmarks=True
)

# índices del iris
LEFT_IRIS = 468
RIGHT_IRIS = 473

# contornos del ojo para X
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

# Índices para párpados
LEFT_EYE_TOP = 159
LEFT_EYE_BOTTOM = 145
RIGHT_EYE_TOP = 386
RIGHT_EYE_BOTTOM = 374

# ----------------------------
# VENTANA DEL CURSOR
# ----------------------------
cursor_window = np.zeros((CURSOR_WINDOW_HEIGHT, CURSOR_WINDOW_WIDTH, 3), dtype=np.uint8)
cv2.namedWindow("Cursor Window", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Cursor Window", CURSOR_WINDOW_WIDTH, CURSOR_WINDOW_HEIGHT)

cursor_radius = 20

# ----------------------------
# CAPTURA
# ----------------------------
cap = cv2.VideoCapture(1)

# ----------------------------
# LOOP PRINCIPAL
# ----------------------------
while True:

    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape

    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = face_mesh.process(frame_rgb)

    cursor_window[:] = 0

    if result.multi_face_landmarks:

        face = result.multi_face_landmarks[0]

        # ------------------------------------
        # DETECTAR PARPADEO
        # ------------------------------------
        left_eye_top = face.landmark[LEFT_EYE_TOP].y
        left_eye_bottom = face.landmark[LEFT_EYE_BOTTOM].y
        right_eye_top = face.landmark[RIGHT_EYE_TOP].y
        right_eye_bottom = face.landmark[RIGHT_EYE_BOTTOM].y

        left_eye_height = abs(left_eye_bottom - left_eye_top)
        right_eye_height = abs(right_eye_bottom - right_eye_top)

        is_blinking = (left_eye_height < blink_threshold) or (right_eye_height < blink_threshold)

        if is_blinking and not is_frozen:
            is_frozen = True
            freeze_start_time = time.time()
            frozen_x = cursor_x_filtered
            frozen_y = cursor_y_filtered
            print("Parpadeo detectado: Cursor congelado por 2 segundos")

        if is_frozen and (time.time() - freeze_start_time) >= freeze_duration:
            is_frozen = False
            print("Congelamiento terminado: Cursor libre")

        # ------------------------------------
        # 1) POSICIÓN DEL IRIS EN TODO EL FRAME (PARA EL Y)
        # ------------------------------------
        iris_left = face.landmark[LEFT_IRIS]
        iris_right = face.landmark[RIGHT_IRIS]

        iris_x = (iris_left.x + iris_right.x) / 2
        iris_y = (iris_left.y + iris_right.y) / 2

        iris_y_px = int(iris_y * h)

        y_norm = ((iris_y_px / h) - 0.5) * 2
        y_norm = np.clip(y_norm, -1, 1)

        # ------------------------------------
        # 2) POSICIÓN DEL IRIS RELATIVO AL OJO (PARA EL X)
        # ------------------------------------
        def eye_center_x(indices):
            return np.mean([face.landmark[i].x for i in indices])

        def eye_width(indices):
            xs = [face.landmark[i].x for i in indices]
            return max(xs) - min(xs)

        left_eye_center_x = eye_center_x(LEFT_EYE)
        right_eye_center_x = eye_center_x(RIGHT_EYE)

        left_eye_width = eye_width(LEFT_EYE)
        right_eye_width = eye_width(RIGHT_EYE)

        iris_x_norm_left  = (iris_left.x  - left_eye_center_x) / (left_eye_width / 2)
        iris_x_norm_right = (iris_right.x - right_eye_center_x) / (right_eye_width / 2)

        x_norm = (iris_x_norm_left + iris_x_norm_right) / 2.0
        x_norm = np.clip(x_norm, -1, 1)

        # ------------------------------------
        # 3) MAPEAR A LA VENTANA GRANDE
        # ------------------------------------
        target_x = CURSOR_WINDOW_WIDTH // 2 + x_norm * SENS_X
        target_y = CURSOR_WINDOW_HEIGHT // 2 + y_norm * SENS_Y

        # ------------------------------------
        # 4) SUAVIZADO EMA
        # ------------------------------------
        if not is_frozen:
            cursor_x_filtered = alpha * target_x + (1 - alpha) * cursor_x_filtered
            cursor_y_filtered = alpha * target_y + (1 - alpha) * cursor_y_filtered
        else:
            cursor_x_filtered = frozen_x
            cursor_y_filtered = frozen_y

        # ------------------------------------
        # 5) CLIP PARA QUE NO SALGA DE LA PANTALLA
        # ------------------------------------
        cursor_x_filtered = np.clip(cursor_x_filtered, cursor_radius, CURSOR_WINDOW_WIDTH - cursor_radius)
        cursor_y_filtered = np.clip(cursor_y_filtered, cursor_radius, CURSOR_WINDOW_HEIGHT - cursor_radius)

        # ------------------------------------
        # DEPURACIÓN
        # ------------------------------------
        print(f"x_norm: {x_norm:.4f}, is_frozen: {is_frozen}, cursor_x: {cursor_x_filtered:.1f}")

        # ------------------------------------
        # 6) DIBUJAR EL CURSOR
        # ------------------------------------
        cv2.circle(cursor_window,
                   (int(cursor_x_filtered), int(cursor_y_filtered)),
                   cursor_radius, (0, 255, 0), -1)

    # mostrar cámaras
    cv2.imshow("Frame", frame)
    cv2.imshow("Cursor Window", cursor_window)

    if cv2.waitKey(1) & 0xFF == 27:
        break


cap.release()
cv2.destroyAllWindows()
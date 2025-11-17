import cv2
import numpy as np

cap = cv2.VideoCapture(0)
cap.set(3, 1280)
cap.set(4, 720)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    h, w, _ = frame.shape

    x1 = w // 3
    x2 = (w // 3) * 2
    y1 = h // 3
    y2 = (h // 3) * 2

    cv2.rectangle(frame, (x1, y1), (x2, y2), (0,255,0), 2)

    recorte = frame[y1:y2, x1:x2]

    gris = cv2.cvtColor(recorte, cv2.COLOR_BGR2GRAY)
    gris = cv2.GaussianBlur(gris, (3,3), 0)

    # THRESHOLD TIPO ORIGINAL PERO AJUSTADO
    _, umbral = cv2.threshold(gris, 25, 255, cv2.THRESH_BINARY_INV)

    # Limpieza para quitar puntitos de luz
    kernel = np.ones((3,3), np.uint8)
    umbral = cv2.morphologyEx(umbral, cv2.MORPH_OPEN, kernel)

    contornos, _ = cv2.findContours(umbral, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    pupila = None
    max_area = 0

    # --- FILTRO IMPORTANTE ---
    for c in contornos:
        area = cv2.contourArea(c)
        if 300 < area < 6000:  # solo áreas razonables para pupila
            if area > max_area:
                max_area = area
                pupila = c

    # DIBUJAR SOLO LA PUPILA REAL
    if pupila is not None:
        x, y, w2, h2 = cv2.boundingRect(pupila)

        cv2.rectangle(frame, (x+x1, y+y1), (x+w2+x1, y+h2+y1), (0,255,0), 2)

        cx = x + w2//2 + x1
        cy = y + h2//2 + y1

        cv2.line(frame, (cx, 0), (cx, h), (0,0,255), 1)
        cv2.line(frame, (0, cy), (w, cy), (0,0,255), 1)

    cv2.imshow("Frame", frame)
    cv2.imshow("Umbral", umbral)

    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()

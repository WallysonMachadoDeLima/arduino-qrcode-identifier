import time

import cv2

# ==============================
# CONFIGURE AQUI:
# Opção 1 (stream do celular via IP Webcam - Android):
# Exemplo de URL:
#   http://SEU_IP:8080/video            (IP Webcam antigo)
#   http://SEU_IP:8080/shot.jpg         (snapshot, não recomendado)
#   http://SEU_IP:8080/video?type=mpjpeg (IP Webcam moderno)
#
# Descomente uma das linhas abaixo e COMENTE a outra.

#camera_source = "http://192.168.0.50:8080/video?type=mpjpeg"  # <- STREAM via Wi-Fi (Android)
camera_source = 0  # <- Webcam (celular como webcam via DroidCam/Iriun/Camo) ou webcam do notebook
# ==============================

def open_capture(source):
    cap = cv2.VideoCapture(source)
    if isinstance(source, str):
        # Para streams MJPEG às vezes ajuda setar o buffer baixo
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap

def main():
    cap = open_capture(camera_source)
    if not cap.isOpened():
        raise RuntimeError("Não foi possível abrir a câmera/stream. Verifique 'camera_source'.")

    detector = cv2.QRCodeDetector()

    last_decode = None
    last_print_t = 0

    print("Pressione ESC para sair.")
    while True:
        ok, frame = cap.read()
        if not ok:
            # Para alguns streams MJPEG, uma reabertura resolve quedas temporárias
            cap.release()
            time.sleep(0.5)
            cap = open_capture(camera_source)
            continue

        # Detecta e decodifica QR
        data, points, _ = detector.detectAndDecode(frame)

        # Desenha o contorno do QR se detectado
        if points is not None and len(points) > 0:
            pts = points.reshape(-1, 2).astype(int)
            for i in range(len(pts)):
                cv2.line(frame, tuple(pts[i]), tuple(pts[(i+1) % len(pts)]), (0, 255, 0), 2)

        # Se decodificou algo, mostra na tela e no console (evita spam se for o mesmo)
        if data:
            if data != last_decode or (time.time() - last_print_t) > 2:
                print(f"[QR LIDO] {data}")
                last_decode = data
                last_print_t = time.time()

            # Mostra o texto no vídeo
            cv2.putText(
                frame, data[:60] + ("..." if len(data) > 60 else ""),
                (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2
            )

        cv2.imshow("Leitor de QRCode - Pressione ESC para sair", frame)
        k = cv2.waitKey(1) & 0xFF
        if k == 27:  # ESC
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

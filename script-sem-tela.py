import time
from datetime import datetime
from urllib.parse import urlparse, urlunparse

import cv2

camera_source = "http://10.160.212.183/video?type=mpjpeg"
# camera_source = 0  # se quiser usar webcam local
# ==============================

def _normalize_ip_webcam_url(url: str) -> str:
    p = urlparse(url)
    if not p.scheme:
        url = "http://" + url
        p = urlparse(url)

    netloc = p.netloc
    if netloc and ":" not in netloc:
        netloc = f"{netloc}:8080"

    path = p.path or "/video"
    query = p.query or "type=mpjpeg" if path == "/video" else p.query

    new = p._replace(netloc=netloc, path=path, query=query)
    return urlunparse(new)

def _candidate_urls(url: str) -> list[str]:
    p = urlparse(_normalize_ip_webcam_url(url))
    base = f"{p.scheme}://{p.netloc}"
    candidates = []

    candidates.append(urlunparse(p))

    common_paths = [
        "/video?type=mpjpeg",
        "/video",
        "/?action=stream",
        "/mjpegfeed",
        "/cam.mjpg",
        "/stream.mjpg",
    ]
    for path in common_paths:
        candidates.append(f"{base}{path}")

    seen = set()
    uniq = []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            uniq.append(c)
    return uniq

def open_capture(source):
    if isinstance(source, int):
        cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
        return cap
    else:
        cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

def open_stream_with_fallback(url: str):
    urls = _candidate_urls(url)
    last_cap = None
    for u in urls:
        cap = open_capture(u)
        if cap.isOpened():
            ok, _ = cap.read()
            if ok:
                print(f"[OK] Conectado em: {u}")
                return cap
            cap.release()
        last_cap = cap
    if last_cap:
        last_cap.release()
    return None

def main():
    if isinstance(camera_source, int):
        cap = open_capture(camera_source)
    else:
        cap = open_stream_with_fallback(camera_source)

    if cap is None or not cap.isOpened():
        raise RuntimeError(
            "Não foi possível abrir a câmera/stream. "
            "Verifique se o app IP Webcam está rodando, o celular e o PC estão na mesma rede, "
            "e use a porta correta (geralmente :8080)."
        )

    detector = cv2.QRCodeDetector()
    last_decode = None
    last_print_t = 0
    last_seen_t = time.time()

    print("Rodando em modo headless (sem janela). Pressione CTRL+C para encerrar.")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                # Reabre em caso de queda
                cap.release()
                time.sleep(0.8)
                if isinstance(camera_source, int):
                    cap = open_capture(camera_source)
                else:
                    cap = open_stream_with_fallback(camera_source)
                if cap is None or not cap.isOpened():
                    print("[Aviso] Falha ao reabrir stream. Tentando novamente...")
                    time.sleep(1.2)
                continue

            # Detecta e decodifica QR
            data, _, _ = detector.detectAndDecode(frame)

            if data:
                now = time.time()
                if data != last_decode or (now - last_print_t) > 2:
                    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print(f"[{ts}] [QR LIDO] {data}")
                    last_decode = data
                    last_print_t = now

            time.sleep(0.005)

    except KeyboardInterrupt:
        print("\nEncerrando...")

    finally:
        cap.release()
        # Nada de cv2.destroyAllWindows() — não abrimos janelas

if __name__ == "__main__":
    main()

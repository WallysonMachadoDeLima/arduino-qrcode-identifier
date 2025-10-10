import time
from datetime import datetime
from urllib.parse import urlparse, urlunparse

import cv2
import numpy as np
import requests

camera_source = "http://10.160.212.183/video?type=mpjpeg"
# camera_source = 0  # webcam local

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
    query = p.query or ("type=mpjpeg" if path == "/video" else p.query)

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

    # snapshot de baixa latência (pull)
    candidates.append(f"{base}/shot.jpg")

    seen = set()
    uniq = []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            uniq.append(c)
    return uniq

def _is_snapshot_url(u: str) -> bool:
    return u.endswith("/shot.jpg")

def open_capture(source):
    if isinstance(source, int):
        cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
        return cap, False
    else:
        cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        # reduzir buffering (nem todas as builds respeitam, mas ajuda)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        # tentar declarar MJPG (algumas câmeras respeitam)
        try:
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        except Exception:
            pass
        return cap, False

def open_stream_with_fallback(url: str):
    urls = _candidate_urls(url)
    last_cap = None
    for u in urls:
        if _is_snapshot_url(u):
            # modo snapshot: não é VideoCapture, mas dá pra “abrir”
            print(f"[OK] Usando snapshots: {u}")
            return None, u  # cap=None, snapshot_url=u

        cap, _ = open_capture(u)
        if cap.isOpened():
            ok, _ = cap.read()
            if ok:
                print(f"[OK] Conectado em: {u}")
                return cap, None
            cap.release()
        last_cap = cap
    if last_cap:
        last_cap.release()
    return None, None

def read_latest_frame(cap: cv2.VideoCapture, max_drops: int = 5):
    """
    Descarrega frames do buffer e pega o mais novo disponível.
    """
    if cap is None:
        return False, None
    drops = 0
    # enquanto ainda houver frame no buffer e não passamos do limite, descarrega
    while drops < max_drops and cap.grab():
        drops += 1
    return cap.retrieve()

def read_snapshot(snapshot_url: str, timeout=0.8):
    """
    Baixa /shot.jpg com timeout curto, retornando frame (BGR) ou None.
    """
    try:
        r = requests.get(snapshot_url, timeout=timeout)
        if r.status_code == 200:
            arr = np.frombuffer(r.content, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            return img
    except requests.RequestException:
        return None
    return None

def main():
    if isinstance(camera_source, int):
        cap, _ = open_capture(camera_source)
        snapshot_url = None
    else:
        cap, snapshot_url = open_stream_with_fallback(camera_source)

    if (cap is None and not snapshot_url) or (cap and not cap.isOpened() and not snapshot_url):
        raise RuntimeError(
            "Não foi possível abrir a câmera/stream. "
            "Verifique IP Webcam, mesma rede e porta (:8080)."
        )

    detector = cv2.QRCodeDetector()
    last_decode = None
    last_print_t = 0

    print("Rodando headless. CTRL+C para encerrar.")
    try:
        while True:
            frame = None
            ok = False

            if snapshot_url:
                frame = read_snapshot(snapshot_url)
                ok = frame is not None
                if not ok:
                    time.sleep(0.2)
            else:
                ok, frame = read_latest_frame(cap, max_drops=10)
                if not ok:
                    # Tentar reabrir
                    if cap:
                        cap.release()
                    time.sleep(0.4)
                    if isinstance(camera_source, int):
                        cap, _ = open_capture(camera_source)
                    else:
                        cap, snapshot_url = open_stream_with_fallback(camera_source)
                    continue

            if not ok or frame is None:
                continue

            # === Detecção otimizada ===
            # Downscale para acelerar (mantendo detalhe suficiente p/ QR).
            # Tente ~720px de largura como alvo mínimo.
            h, w = frame.shape[:2]
            target_min_w = 720
            if w > target_min_w:
                scale = target_min_w / float(w)
                small = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            else:
                small = frame

            data, _, _ = detector.detectAndDecode(small)

            if data:
                now = time.time()
                if data != last_decode or (now - last_print_t) > 2:
                    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print(f"[{ts}] [QR LIDO] {data}")
                    last_decode = data
                    last_print_t = now

            # pular um pouco para reduzir CPU e latência percebida
            time.sleep(0.003)

    except KeyboardInterrupt:
        print("\nEncerrando...")

    finally:
        if 'cap' in locals() and cap:
            cap.release()
        # sem destroyAllWindows()

if __name__ == "__main__":
    main()

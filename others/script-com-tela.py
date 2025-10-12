import os
import sys
import time
from urllib.parse import urlparse, urlunparse

import cv2

# --- CONFIG ---
# Para webcam local, mantenha "camera_source = 0".
# Para IP Webcam, use algo como "http://10.160.212.183:8080"
camera_source = 0  # ou "http://SEU_IP:8080"
# --------------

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
    cand = [
        urlunparse(p),
        f"{base}/video?type=mpjpeg",
        f"{base}/video",
        f"{base}/?action=stream",
        f"{base}/mjpegfeed",
        f"{base}/cam.mjpg",
        f"{base}/stream.mjpg",
        f"{base}/shot.jpg",  # snapshot (para testar conectividade)
    ]
    seen, uniq = set(), []
    for c in cand:
        if c not in seen:
            seen.add(c)
            uniq.append(c)
    return uniq

def _is_macos() -> bool:
    return sys.platform == "darwin"

def open_capture(source):
    if isinstance(source, int):
        # macOS precisa usar AVFoundation para webcam
        backend = cv2.CAP_AVFOUNDATION if _is_macos() else cv2.CAP_DSHOW
        cap = cv2.VideoCapture(source, backend)
        return cap
    else:
        # Para URL, use FFmpeg; buffersize baixo reduz latência
        cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        try:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass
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
        print(f"[FAIL] Não abriu: {u}")
        last_cap = cap
    if last_cap:
        last_cap.release()
    return None

def main():
    # Logs úteis
    print("OpenCV:", cv2.__version__)
    print("Platform:", sys.platform)
    if isinstance(camera_source, str):
        print("Source (URL):", camera_source)
    else:
        print("Source (device index):", camera_source)

    # Abre fonte
    if isinstance(camera_source, int):
        cap = open_capture(camera_source)
    else:
        cap = open_stream_with_fallback(camera_source)

    if cap is None or not cap.isOpened():
        raise RuntimeError(
            "Não foi possível abrir a câmera/stream.\n"
            "- macOS (webcam): dê permissão de Câmera ao Terminal / app.\n"
            "- IP Webcam: verifique IP/porta (:8080), mesma rede e se /video ou /shot.jpg responde."
        )

    detector = cv2.QRCodeDetector()
    last_decode = None
    last_print_t = 0

    print("Pressione ESC para sair.")
    while True:
        ok, frame = cap.read()
        if not ok or frame is None:
            # tenta reabrir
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

        # QR detect/decode
        data, points, _ = detector.detectAndDecode(frame)
        if points is not None and len(points) > 0:
            pts = points.reshape(-1, 2).astype(int)
            for i in range(len(pts)):
                cv2.line(frame, tuple(pts[i]), tuple(pts[(i+1) % len(pts)]), (0, 255, 0), 2)

        if data:
            if data != last_decode or (time.time() - last_print_t) > 2:
                print(f"[QR LIDO] {data}")
                last_decode = data
                last_print_t = time.time()
            shown = data[:60] + ("..." if len(data) > 60 else "")
            cv2.putText(frame, shown, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        cv2.imshow("Leitor de QRCode - Pressione ESC para sair", frame)
        if (cv2.waitKey(1) & 0xFF) == 27:  # ESC
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
    main()

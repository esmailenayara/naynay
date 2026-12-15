"""Efeito de pele 'Suave' (escolha da Dra. em 15/12/2026): uniformiza e dá leve viço só na pele,
mantendo olhos, sobrancelhas, cabelo e textura fina. Uso: python3 -I pele.py entrada.mkv saida.mkv [forca=0.5]"""
import cv2, numpy as np, subprocess, sys

def mascara_pele(img):
    y, cr, cb = cv2.split(cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb).astype(np.float32))
    m = ((cr > 136) & (cr < 172) & (cb > 85) & (cb < 128) & (y > 60)).astype(np.float32)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    return cv2.GaussianBlur(m, (0, 0), 6)

def beleza(img, forca=0.5, vico=0.03):
    m = mascara_pele(img)[..., None]
    f = img.astype(np.float32)
    lisa = cv2.GaussianBlur(cv2.bilateralFilter(img, 0, 22, 9).astype(np.float32), (0, 0), 1.2)
    fino = f - cv2.GaussianBlur(f, (0, 0), 1.0)
    out = (lisa + 0.45 * fino) * (1 + vico) + 2
    return np.clip(f * (1 - forca * m) + out * (forca * m), 0, 255).astype(np.uint8)

if __name__ == "__main__":
    ent, sai = sys.argv[1], sys.argv[2]; forca = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
    w, h = 1080, 1920
    lê = subprocess.Popen(["ffmpeg", "-v", "error", "-i", ent, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    es = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "30", "-i", "-",
                           "-i", ent, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "14",
                           "-pix_fmt", "yuv420p", "-c:a", "copy", sai], stdin=subprocess.PIPE)
    n = 0
    while True:
        b = lê.stdout.read(w * h * 3)
        if len(b) < w * h * 3: break
        es.stdin.write(beleza(np.frombuffer(b, np.uint8).reshape(h, w, 3), forca).tobytes()); n += 1
    es.stdin.close(); es.wait(); lê.wait()
    print(f"pele: {n} quadros", flush=True)

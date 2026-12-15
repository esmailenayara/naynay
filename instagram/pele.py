"""Efeito de pele 'Suave' (escolha da Dra. em 15/12/2026): uniformiza e dá leve viço só na pele,
mantendo olhos, sobrancelhas, cabelo e textura fina. Também aplica a vinheta (cantos levemente escuros).
Trabalha em 16 bits e grava em 10 bits: em 8 bits as paredes lisas ficavam com "ondulações" (degraus).
Uso: python3 -I pele.py entrada.mkv saida.mkv [forca=0.5] [vinheta=0.5 (0 = sem)]"""
import cv2, numpy as np, subprocess, sys

def mascara_pele(rgb):   # rgb float 0..255
    y, cr, cb = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2YCrCb))
    m = ((cr > 136) & (cr < 172) & (cb > 85) & (cb < 128) & (y > 60)).astype(np.float32)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    return cv2.GaussianBlur(m, (0, 0), 6)

def beleza(f, forca=0.5, vico=0.03):   # f: float32 0..255
    m = mascara_pele(f)[..., None]
    lisa = cv2.GaussianBlur(cv2.bilateralFilter(f, 0, 22, 9), (0, 0), 1.2)
    fino = f - cv2.GaussianBlur(f, (0, 0), 1.0)
    out = (lisa + 0.45 * fino) * (1 + vico) + 2
    return f * (1 - forca * m) + out * (forca * m)

def vinheta(w, h, ang):   # mesma fórmula do filtro vignette do ffmpeg: cos(ang*d/dmax)^4
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - w / 2, yy - h / 2) / np.hypot(w / 2, h / 2)
    return (np.cos(ang * d) ** 4)[..., None].astype(np.float32)

if __name__ == "__main__":
    ent, sai = sys.argv[1], sys.argv[2]
    forca = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
    ang = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
    w, h = 1080, 1920
    V = vinheta(w, h, ang) if ang > 0 else None
    le = subprocess.Popen(["ffmpeg", "-v", "error", "-i", ent, "-vf", "scale=in_color_matrix=bt709:in_range=tv",
                           "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], stdout=subprocess.PIPE)
    es = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}", "-r", "30", "-i", "-",
                           "-i", ent, "-map", "0:v", "-map", "1:a?",
                           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                           "-c:a", "copy", sai], stdin=subprocess.PIPE)
    n, tam = 0, w * h * 6
    while True:
        b = le.stdout.read(tam)
        if len(b) < tam: break
        f = np.frombuffer(b, np.uint16).reshape(h, w, 3).astype(np.float32) / 257.0
        if forca > 0: f = beleza(f, forca)
        if V is not None: f = f * V
        es.stdin.write(np.clip(f * 257.0 + 0.5, 0, 65535).astype(np.uint16).tobytes()); n += 1
    es.stdin.close(); es.wait(); le.wait()
    print(f"pele: {n} quadros", flush=True)

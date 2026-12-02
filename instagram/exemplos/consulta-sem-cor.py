"""Vídeo da consulta (paciente falando do resultado): SEM MEXER NA COR, sem desfoque. Só legenda, efeitos e música.
Uso: python3 -I consulta.py"""
import difflib, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import montar_lote as ml
from montar_lote import sh, saida, norm, IG

NOME = "consulta"
BRUTO = "../../video5/bruto.bin"
PAL = "../../video5/medium.json"
pasta = f"edicao/{NOME}"; os.makedirs(f"{pasta}/trechos", exist_ok=True)
FIM = 39.7
# trechos contínuos (nada é cortado): só mudam o enquadramento/efeito na troca de frase
CORTES = [0, 8.1, 16.5, 22.85, 27.55, 31.25, FIM]
# texto revisado (o áudio é de conversa; trechos sem legenda = fala que não deu para entender com certeza)
TEXTO = [
    (0.0, 7.9, "Eu amei, adorei, nem esperava tanto. Não esperava, não esperava. Mas dá um viço na pele, né?"),
    (8.3, 16.0, "Assim, o que mais me incomodava aqui era realmente essa. Aí eu apertava assim, a pele ficava bem."),
    (15.8, 16.5, "Flácida."),
    (16.5, 22.8, "É, aparecendo assim, aí. E essa parte foi a que melhorou muito pra mim. Aqui mudou bastante também."),
    (24.6, 25.8, "E botox pra você."),
    (25.7, 27.5, "O que você achou do bigode chinês?"),
    (27.6, 31.2, "Muito diferente. E eu tinha te falado isso, né? Da maquiagem."),
    (31.3, 39.2, "Que foi o que mais me incomodava. Porque eu fui usar a base e não ficou aquele marcado do lado, realmente."),
]
ml.DESTAQUE[NOME] = ["amei", "vico", "melhorou muito", "botox", "bigode chines", "maquiagem"]

# 1) trechos com enquadramento alternado + efeitos (aproximação / brilho), cor intocada
lista = []
for gi, (a, b) in enumerate(zip(CORTES, CORTES[1:])):
    z = 1.0 if gi % 2 == 0 else 1.12
    w, h = 1080 / z, 1920 / z
    x = (1080 - w) / 2; y = min(max(940 - h * 0.45, 0), 1920 - h)
    vf = f"crop={w:.0f}:{h:.0f}:{x:.0f}:{y:.0f},scale=1080:1920:flags=lanczos,setsar=1"
    if gi % 2 == 1:
        p = "min(t/0.45\\,1)"; kz = f"(1+0.07*{p}*(2-{p}))"
        vf += (f",scale=w='trunc(1080*{kz}/2)*2':h='trunc(1920*{kz}/2)*2':eval=frame:flags=bicubic,"
               f"crop=1080:1920:'(iw-1080)/2':'(ih-1920)*0.45'")
    if gi > 0 and gi % 2 == 0:
        vf += (",format=yuv420p,split[a][b];[b]gblur=sigma=30[g];"
               "[a][g]blend=c0_expr='min(255\\,A+B*0.4*max(0\\,1-T/0.3))':c1_expr=A:c2_expr=A")
    out = f"{pasta}/trechos/{gi:02d}.mp4"; lista.append(f"file 'trechos/{gi:02d}.mp4'")
    sh("ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", BRUTO, "-filter_complex", vf,
       "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
       "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", out)
open(f"{pasta}/lista.txt", "w").write("\n".join(lista) + "\n")
corte = f"{pasta}/corte.mkv"
sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{pasta}/lista.txt", "-c", "copy", corte)
total = float(saida("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", corte))

# 2) palavras revisadas com o tempo das palavras reconhecidas (alinhamento)
P = json.load(open(PAL))
itens = []
for a, b, txt in TEXTO:
    orig = [w for w in P if a - 0.15 <= (w["ini"] + w["fim"]) / 2 <= b + 0.15]
    novas = txt.split()
    sm = difflib.SequenceMatcher(None, [norm(w["texto"]) for w in orig], [norm(x) for x in novas])
    tempos = [None] * len(novas)
    for bl in sm.get_matching_blocks():
        for k in range(bl.size): tempos[bl.b + k] = (orig[bl.a + k]["ini"], orig[bl.a + k]["fim"])
    # interpola as que não casaram
    t0 = orig[0]["ini"] if orig else a; t1 = orig[-1]["fim"] if orig else b
    for i in range(len(novas)):
        if tempos[i] is None:
            ant = next((tempos[j][1] for j in range(i - 1, -1, -1) if tempos[j]), t0)
            j2 = next((j for j in range(i + 1, len(novas)) if tempos[j]), None)
            prox = tempos[j2][0] if j2 is not None else t1
            n = (j2 if j2 is not None else len(novas)) - i
            passo = max(prox - ant, 0.1) / (n + 1)
            tempos[i] = (ant + passo * 0.5, ant + passo * 1.0)
    for x, (ti, tf) in zip(novas, tempos):
        itens.append(("ed", {"ini": round(ti, 2), "fim": round(max(tf, ti + 0.08), 2), "texto": x}))
ass = ml.legendas(NOME, itens, lambda f, t: t, total)
# sala toda branca: halo escuro mais forte na legenda e "sombra" escura (no lugar do brilho branco) no destaque
ass = ass.replace("\\3a&H70&\\bord4\\blur8", "\\3a&H18&\\bord7\\blur9")
ass = re.sub(r"(Style: DestaqueBrilho,[^,]*,\d+),&H60FFFFFF,&H60FFFFFF,&H40FFFFFF", r"\1,&H401A2430,&H401A2430,&H381A2430", ass)


def _t(x): h, m, sec = x.split(":"); return int(h) * 3600 + int(m) * 60 + float(sec)
def _f(t): return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
# destaque curto demais (fala emendada): fica no mínimo 0,9 s; a legenda seguinte espera (sem perder palavra)
cab, dl = ass.split("[Events]")[0], []
linhas = ass.split("\n")
ev = [l for l in linhas if l.startswith("Dialogue:")]
outros = [l for l in linhas if not l.startswith("Dialogue:")]
d = [l.split(",", 9) for l in ev]
for x in d:
    if x[3] == "Destaque" and _t(x[2]) - _t(x[1]) < 0.75:
        ini, fim = _t(x[1]), _t(x[1]) + 0.75
        for y in d:
            if y[3].startswith("Destaque") and y[1] == x[1]: y[2] = _f(fim)
        # a legenda seguinte começa quando o destaque sai; se ficar curta demais, o texto dela vai para a próxima
        seg = sorted([y for y in d if y[3] == "Fala" and ini < _t(y[1]) < fim + 0.6], key=lambda y: _t(y[1]))
        for k, y in enumerate(seg):
            if _t(y[1]) >= fim: break
            if _t(y[2]) - fim >= 0.4:
                y[1] = _f(fim); break
            prox = seg[k + 1] if k + 1 < len(seg) else None
            if prox is None: y[1] = _f(fim); break
            prox[9] = re.sub(r"^({[^}]*})", lambda m: m.group(1) + re.sub(r"{[^}]*}", "", y[9]) + " ", prox[9])
            prox[1] = _f(max(_t(prox[1]), fim)); y[3] = "APAGAR"
# trecho 24,5–31,5 s (troca rápida entre a paciente e a Dra.): legendas montadas à mão
TAG = "{\\3c&H1A2430&\\3a&H18&\\bord7\\blur9\\pos(540,1430)\\fad(60,0)}"
MAO_FALA = [(24.55, 25.40, "E botox pra você."), (26.10, 26.75, "O que você achou"), (26.75, 27.30, "do bigode chinês?"),
            (29.10, 29.95, "te falado isso, né?"), (29.95, 30.30, "Da maquiagem.")]
MAO_DEST = {"botox": (25.40, 26.10), "bigode chines": (27.30, 28.00), "maquiagem": (30.30, 31.46)}
for y in d:
    if y[3] == "Fala" and 24.5 <= _t(y[1]) < 31.46 and not (27.9 <= _t(y[1]) < 29.1): y[3] = "APAGAR"
    if y[3].startswith("Destaque") and norm(re.sub(r"{[^}]*}", "", y[9])) .replace(" ", "") in [k.replace(" ", "") for k in MAO_DEST]:
        k = next(k for k in MAO_DEST if k.replace(" ", "") == norm(re.sub(r"{[^}]*}", "", y[9])).replace(" ", ""))
        y[1], y[2] = _f(MAO_DEST[k][0]), _f(MAO_DEST[k][1])
for y in d:   # "Muito diferente." / "E eu tinha" encaixam depois do destaque
    if y[3] == "Fala" and 27.9 <= _t(y[1]) < 29.1: y[1] = _f(max(_t(y[1]), 28.00))
for y in d:   # legenda que ficava parada no silêncio antes do trecho
    if y[3] == "Fala" and _t(y[1]) < 24.55 < _t(y[2]): y[2] = _f(min(_t(y[2]), _t(y[1]) + 1.2, 24.55))
for a0, a1, txt in MAO_FALA:
    d.append(["Dialogue: 0", _f(a0), _f(a1), "Fala", "", "0", "0", "0", "", TAG + txt])
ass = "\n".join([l for l in linhas if not l.startswith("Dialogue:")] + [",".join(y) for y in d if y[3] != "APAGAR"]) + "\n"
open(f"{pasta}/legendas.ass", "w").write(ass)

# 3) final: só a voz limpa (ela NÃO quer música neste), SEM filtro de cor, sem grão
af = ("[0:a]highpass=f=80,afftdn=nf=-25,acompressor=threshold=-18dB:ratio=3:attack=5:release=80,"
      "loudnorm=I=-14:TP=-1.5:LRA=8,aresample=48000[a]")
final = f"{pasta}/{NOME}.mp4"
sh("ffmpeg", "-v", "error", "-y", "-i", corte, "-filter_complex",
   f"[0:v]ass={pasta}/legendas.ass:fontsdir={IG}/fontes[v];{af}", "-map", "[v]", "-map", "[a]",
   "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p", "-r", "30",
   "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
   "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", final)
shutil.rmtree(f"{pasta}/trechos", ignore_errors=True)
print("pronto:", final, f"({total:.1f} s)")

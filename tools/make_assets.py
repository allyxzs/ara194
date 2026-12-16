#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) do ARA 194.

Cena: painel escuro ciano com a sala de 4×3 m vista de cima, a
trajetória da demo em lima e os três ultrassônicos em pílulas.
O GIF faz o robô percorrer a trajetória comando a comando.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from robotica_essencial.core import rodar_demo  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")
LARG, ALT = 820, 460
FUNDO = (4, 20, 28)
VIDRO = (8, 47, 66)
BORDA = (34, 211, 238)
TEXTO = (236, 254, 255)
MUTED = (125, 211, 232)
CIANO = (34, 211, 238)
LIMA = (163, 230, 53)
ESCURO = (3, 34, 46)

DEMO = rodar_demo()
TRAJ = DEMO["trajetoria"]


def fonte(tamanho, negrito=False):
    candidatos = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for c in candidatos:
        if os.path.exists(c):
            return ImageFont.truetype(c, tamanho)
    return ImageFont.load_default()


def cena(passo=len(TRAJ) - 1):
    img = Image.new("RGB", (LARG, ALT), FUNDO)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([560, -260, 1060, 220], fill=(14, 74, 99, 150))
    x = 36
    for i, rotulo in enumerate(["Painel do robô", "Sensores", "Motores", "127.0.0.1:1940"]):
        larg = 26 + len(rotulo) * 8
        cor = CIANO if i == 0 else VIDRO
        d.rounded_rectangle([x, 24, x + larg, 54], 15, fill=cor, outline=BORDA)
        d.text((x + larg / 2, 39), rotulo, font=fonte(14, i == 0),
               fill=ESCURO if i == 0 else TEXTO, anchor="mm")
        x += larg + 10
    d.text((36, 72), "ARA 194 · Robótica Essencial", font=fonte(32, True), fill=TEXTO)
    d.text((36, 112), "Sensores, motores e primeiros robôs — ensaio antes do hardware",
           font=fonte(16), fill=MUTED)
    # sala 4x3 vista de cima
    gx, gy, esc = 36, 152, 118
    d.rounded_rectangle([gx, gy, gx + 4 * esc, gy + 3 * esc], 16,
                        fill=(6, 42, 58), outline=CIANO, width=3)
    for i in range(1, 4):
        d.line([gx + i * esc, gy, gx + i * esc, gy + 3 * esc], fill=(21, 94, 117))
    for i in range(1, 3):
        d.line([gx, gy + i * esc, gx + 4 * esc, gy + i * esc], fill=(21, 94, 117))

    def px(v):
        return gx + v * esc

    def py(v):
        return gy + (3 - v) * esc

    pontos = [(px(p[0]), py(p[1])) for p in TRAJ[:passo + 1]]
    if len(pontos) > 1:
        d.line(pontos, fill=LIMA, width=5, joint="curve")
    for p in TRAJ[:passo + 1]:
        d.ellipse([px(p[0]) - 6, py(p[1]) - 6, px(p[0]) + 6, py(p[1]) + 6], fill=CIANO)
    # robô na pose do passo
    rx, ry, rumo = TRAJ[passo]
    cx, cy = px(rx), py(ry)
    ang = math.radians(rumo)
    frente = (cx + 26 * math.cos(ang), cy - 26 * math.sin(ang))
    d.rounded_rectangle([cx - 20, cy - 16, cx + 20, cy + 16], 9, fill=CIANO)
    d.line([(cx, cy), frente], fill=ESCURO, width=5)
    d.ellipse([frente[0] - 5, frente[1] - 5, frente[0] + 5, frente[1] + 5], fill=LIMA)
    # cartões e sensores à direita
    numeros = [(f"{DEMO['distancia_m']:.2f} m", "metros rodados"),
               (f"{round(DEMO['giro_total_graus'])}°", "giro total"),
               (f"{DEMO['bateria_restante_pct']:.1f}%", "bateria restante")]
    by = 152
    for valor, rotulo in numeros:
        d.rounded_rectangle([540, by, 784, by + 62], 16, fill=VIDRO, outline=BORDA)
        d.text((560, by + 8), valor, font=fonte(26, True), fill=CIANO)
        d.text((560, by + 40), rotulo, font=fonte(13), fill=MUTED)
        by += 74
    s = DEMO["sensores"]
    sensores = [("esq.", s["esquerda_m"]), ("frente", s["frente_m"]), ("dir.", s["direita_m"])]
    sx = 540
    for rotulo, valor in sensores:
        d.rounded_rectangle([sx, by + 2, sx + 76, by + 58], 28, fill=VIDRO, outline=BORDA)
        d.text((sx + 38, by + 20), f"{valor:.2f}", font=fonte(17, True), fill=CIANO, anchor="mm")
        d.text((sx + 38, by + 42), rotulo, font=fonte(11), fill=MUTED, anchor="mm")
        sx += 84
    d.text((36, 428), "ultrassom em metros · decisão: seguir (frente livre)",
           font=fonte(14), fill=MUTED)
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena().save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(p) for p in range(len(TRAJ))] + [cena()]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=520, loop=0)
    print("assets gerados: print.png, demo.gif")


if __name__ == "__main__":
    main()

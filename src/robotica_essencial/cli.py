"""CLI do ARA 194 Robótica Essencial."""
import json
import sys

from . import __version__
from .core import (ErroRobo, Pose, Robo, SALA_DEMO, decidir_desvio,
                   ler_sensores, rodar_demo, simular)
from .server import servir


def gerar_grafico_svg():
    """Trajetória da demo na sala, determinística byte a byte."""
    d = rodar_demo()
    larg_sala, prof_sala = d["sala_m"]
    larg, alt, margem = 820, 560, 70
    esc = min((larg - 2 * margem) / larg_sala, (alt - 170) / prof_sala)
    ox, oy = margem, 110

    def x(v):
        return ox + v * esc

    def y(v):
        return oy + (prof_sala - v) * esc

    pontos = " ".join(f"{x(px):.1f},{y(py):.1f}" for px, py, _ in d["trajetoria"])
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{alt}" viewBox="0 0 {larg} {alt}">',
        f'<rect width="{larg}" height="{alt}" fill="#04141c"/>',
        f'<text x="{margem}" y="48" font-family="sans-serif" font-size="24" font-weight="bold" fill="#ecfeff">Trajetória do robô na sala de 4 × 3 m</text>',
        f'<text x="{margem}" y="74" font-family="sans-serif" font-size="14" fill="#7dd3e8">ARA 194 · Robótica Essencial — {d["distancia_m"]} m rodados, giro total de {d["giro_total_graus"]}°</text>',
        f'<rect x="{x(0):.1f}" y="{y(prof_sala):.1f}" width="{larg_sala * esc:.1f}" height="{prof_sala * esc:.1f}" fill="#062a3a" stroke="#22d3ee" stroke-width="3" rx="10"/>',
    ]
    for i in range(int(larg_sala) + 1):
        partes.append(f'<line x1="{x(i):.1f}" y1="{y(0):.1f}" x2="{x(i):.1f}" y2="{y(prof_sala):.1f}" stroke="#155e75" stroke-width="1"/>')
    for i in range(int(prof_sala) + 1):
        partes.append(f'<line x1="{x(0):.1f}" y1="{y(i):.1f}" x2="{x(larg_sala):.1f}" y2="{y(i):.1f}" stroke="#155e75" stroke-width="1"/>')
    partes.append(f'<polyline points="{pontos}" fill="none" stroke="#a3e635" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>')
    for px, py, _ in d["trajetoria"]:
        partes.append(f'<circle cx="{x(px):.1f}" cy="{y(py):.1f}" r="7" fill="#22d3ee"/>')
    fim = d["pose_final"]
    partes.append(
        f'<text x="{margem}" y="{alt - 24}" font-family="sans-serif" font-size="15" fill="#7dd3e8">'
        f'pose final ({fim["x"]}, {fim["y"]}) rumo {fim["rumo_graus"]}° · bateria {d["bateria_restante_pct"]}% · '
        f'ultrassom frente {d["sensores"]["frente_m"]} m</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"


def _imprimir_resumo(titulo, d):
    print(titulo)
    print(f"  velocidade máxima da roda: {d.get('velocidade_max_ms', '—')} m/s")
    fim = d["pose_final"]
    print(f"  pose final: x={fim['x']} m, y={fim['y']} m, rumo={fim['rumo_graus']}°")
    print(f"  distância: {d['distancia_m']} m · giro total: {d['giro_total_graus']}° · tempo: {d['tempo_s']} s")
    print(f"  energia: {d['energia_wh']} Wh · bateria restante: {d['bateria_restante_pct']}%")
    s = d["sensores"]
    print(f"  ultrassom: frente {s['frente_m']} m · esquerda {s['esquerda_m']} m · direita {s['direita_m']} m")
    print(f"  decisão de desvio: {d['decisao']['acao']} ({d['decisao']['motivo']})")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    comando = argv[0] if argv else "ajuda"
    try:
        if comando in ("ajuda", "--help"):
            print(__doc__.strip())
            print("""
Uso:
  ara194 demo                      demonstração determinística offline
  ara194 simular <arquivo.json>    simula {"comandos": [...], "robo": {...}, "sala_m": [4, 3]}
  ara194 grafico [saida.svg]       trajetória da demo em SVG
  ara194 serve                     página local em http://127.0.0.1:1940
  ara194 --version""")
        elif comando in ("--version", "version"):
            print("ara194", __version__)
        elif comando == "demo":
            _imprimir_resumo(
                "ARA 194 · Robótica Essencial — demonstração (referência 2026-12-16)",
                rodar_demo())
        elif comando == "simular":
            if len(argv) < 2:
                print("uso: ara194 simular <arquivo.json>", file=sys.stderr)
                return 2
            with open(argv[1], encoding="utf-8") as f:
                dados = json.load(f)
            robo = Robo(**{k: float(v) for k, v in (dados.get("robo") or {}).items()
                           if k in Robo.__dataclass_fields__})
            pose_dados = dados.get("pose_inicial") or {}
            pose = Pose(x=float(pose_dados.get("x", 0.5)), y=float(pose_dados.get("y", 0.5)),
                        rumo_graus=float(pose_dados.get("rumo_graus", 0)))
            sala_dados = dados.get("sala_m") or list(SALA_DEMO)
            sala = (float(sala_dados[0]), float(sala_dados[1]))
            r = simular(robo, dados.get("comandos"), pose)
            sensores = ler_sensores(r.pose_final, sala)
            _imprimir_resumo("Simulação do arquivo:", {
                "velocidade_max_ms": round(robo.velocidade_max_ms, 3),
                "pose_final": {"x": round(r.pose_final.x, 3), "y": round(r.pose_final.y, 3),
                               "rumo_graus": round(r.pose_final.rumo_graus, 1)},
                "distancia_m": round(r.distancia_m, 3),
                "giro_total_graus": round(r.giro_total_graus, 1),
                "tempo_s": r.tempo_s,
                "energia_wh": round(r.energia_wh, 5),
                "bateria_restante_pct": round(r.bateria_restante_pct, 2),
                "sensores": sensores,
                "decisao": decidir_desvio(sensores),
            })
        elif comando == "grafico":
            saida = argv[1] if len(argv) > 1 else "assets/grafico.svg"
            with open(saida, "w", encoding="utf-8") as f:
                f.write(gerar_grafico_svg())
            print("gráfico escrito em", saida)
        elif comando == "serve":
            servir()
        else:
            print(f"comando desconhecido: {comando}", file=sys.stderr)
            return 2
    except ErroRobo as e:
        print("erro:", e, file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError) as e:
        print("erro:", e, file=sys.stderr)
        return 1
    return 0

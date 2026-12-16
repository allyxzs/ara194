"""Servidor HTTP local do ARA 194, só em 127.0.0.1:1940 (stdlib)."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import (ErroRobo, Pose, Robo, SALA_DEMO, decidir_desvio,
                   ler_sensores, rodar_demo, simular)
from .web import PAGINA_HTML

PORTA = 1940


def _resumo(robo, comandos, pose, sala):
    r = simular(robo, comandos, pose)
    sensores = ler_sensores(r.pose_final, sala)
    return {
        "sala_m": list(sala),
        "pose_final": {"x": round(r.pose_final.x, 3), "y": round(r.pose_final.y, 3),
                       "rumo_graus": round(r.pose_final.rumo_graus, 1)},
        "distancia_m": round(r.distancia_m, 3),
        "giro_total_graus": round(r.giro_total_graus, 1),
        "tempo_s": r.tempo_s,
        "energia_wh": round(r.energia_wh, 5),
        "bateria_restante_pct": round(r.bateria_restante_pct, 2),
        "sensores": sensores,
        "decisao": decidir_desvio(sensores),
        "trajetoria": r.trajetoria,
    }


class Manipulador(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silêncio no terminal
        pass

    def _json(self, status, dados):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path == "/":
            corpo = PAGINA_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif self.path == "/api/health":
            self._json(200, {"ok": True, "agente": "ara194", "porta": PORTA})
        elif self.path == "/api/demo":
            self._json(200, rodar_demo())
        else:
            self._json(404, {"erro": "rota não encontrada"})

    def do_POST(self):
        if self.path != "/api/simular":
            self._json(404, {"erro": "rota não encontrada"})
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
            if tamanho > 65536:
                raise ErroRobo("corpo grande demais")
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
            robo = Robo(**{k: float(v) for k, v in (dados.get("robo") or {}).items()
                           if k in Robo.__dataclass_fields__})
            pose_dados = dados.get("pose_inicial") or {"x": 2.0, "y": 1.5, "rumo_graus": 0}
            pose = Pose(x=float(pose_dados.get("x", 0)), y=float(pose_dados.get("y", 0)),
                        rumo_graus=float(pose_dados.get("rumo_graus", 0)))
            sala_dados = dados.get("sala_m") or list(SALA_DEMO)
            sala = (float(sala_dados[0]), float(sala_dados[1]))
            self._json(200, _resumo(robo, dados.get("comandos"), pose, sala))
        except ErroRobo as e:
            self._json(400, {"erro": str(e)})
        except (ValueError, TypeError, KeyError, IndexError):
            self._json(400, {"erro": "JSON inválido ou campos fora do esperado"})


def servir(porta=PORTA):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)
    print(f"ARA 194 · Robótica Essencial em http://127.0.0.1:{porta} "
          "(só local, Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    return servidor

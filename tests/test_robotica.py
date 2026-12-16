import json
import math
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from robotica_essencial.cli import gerar_grafico_svg
from robotica_essencial.core import (
    ErroRobo, Pose, Robo, decidir_desvio, distancia_parede, ler_sensores,
    rodar_demo, simular,
)
from robotica_essencial.server import Manipulador
from http.server import ThreadingHTTPServer


class TestCinematica(unittest.TestCase):
    def test_reto(self):
        robo = Robo()
        r = simular(robo, [{"duracao_s": 2, "pwm_esq": 100, "pwm_dir": 100}])
        esperado = robo.velocidade_max_ms * 2
        self.assertAlmostEqual(r.pose_final.x, esperado, places=6)
        self.assertAlmostEqual(r.pose_final.y, 0.0, places=9)
        self.assertAlmostEqual(r.distancia_m, esperado, places=6)

    def test_giro_no_lugar(self):
        robo = Robo()
        # omega = 2*v_max*0,5 / distancia; tempo para 90 graus:
        v = robo.velocidade_roda(50)
        tempo = (math.pi / 2) * robo.distancia_rodas_m / (2 * v)
        r = simular(robo, [{"duracao_s": tempo, "pwm_esq": -50, "pwm_dir": 50}],
                    Pose(x=1, y=1))
        self.assertAlmostEqual(r.pose_final.rumo_graus, 90.0, places=4)
        self.assertAlmostEqual(r.pose_final.x, 1.0, places=6)
        self.assertAlmostEqual(r.pose_final.y, 1.0, places=6)
        self.assertAlmostEqual(r.distancia_m, 0.0, places=9)

    def test_curva_e_energia(self):
        r = simular(Robo(), [{"duracao_s": 1, "pwm_esq": 0, "pwm_dir": 100}])
        self.assertGreater(r.pose_final.rumo_graus, 0)
        self.assertGreater(r.energia_wh, 0)
        self.assertLess(r.bateria_restante_pct, 100)
        parado = simular(Robo(), [{"duracao_s": 5, "pwm_esq": 0, "pwm_dir": 0}])
        self.assertEqual(parado.energia_wh, 0)
        self.assertEqual(parado.bateria_restante_pct, 100)

    def test_validacao(self):
        with self.assertRaises(ErroRobo):
            simular(Robo(), [{"duracao_s": 1, "pwm_esq": 150, "pwm_dir": 0}])
        with self.assertRaises(ErroRobo):
            simular(Robo(), [])
        with self.assertRaises(ErroRobo):
            simular(Robo(raio_roda_m=9), [{"duracao_s": 1, "pwm_esq": 0, "pwm_dir": 0}])


class TestSensores(unittest.TestCase):
    def test_distancias_na_sala(self):
        pose = Pose(x=1.0, y=1.0, rumo_graus=0)
        self.assertAlmostEqual(distancia_parede(pose, (4.0, 3.0), 0), 3.0)
        self.assertAlmostEqual(distancia_parede(pose, (4.0, 3.0), 90), 2.0)
        self.assertAlmostEqual(distancia_parede(pose, (4.0, 3.0), -90), 1.0)
        sensores = ler_sensores(Pose(x=3.9, y=1.5, rumo_graus=0), (4.0, 3.0))
        self.assertAlmostEqual(sensores["frente_m"], 0.1, places=3)

    def test_decisao_de_desvio(self):
        livre = decidir_desvio({"frente_m": 2.0, "esquerda_m": 1.0, "direita_m": 1.0})
        self.assertEqual(livre["acao"], "seguir")
        perto = decidir_desvio({"frente_m": 0.1, "esquerda_m": 1.5, "direita_m": 0.5})
        self.assertEqual(perto["acao"], "girar-esquerda")
        perto2 = decidir_desvio({"frente_m": 0.1, "esquerda_m": 0.5, "direita_m": 1.5})
        self.assertEqual(perto2["acao"], "girar-direita")


class TestDemoEGrafico(unittest.TestCase):
    def test_demo_deterministica(self):
        self.assertEqual(rodar_demo(), rodar_demo())
        d = rodar_demo()
        self.assertGreater(d["distancia_m"], 1.0)
        self.assertEqual(len(d["trajetoria"]), 6)

    def test_grafico_deterministico(self):
        self.assertEqual(gerar_grafico_svg(), gerar_grafico_svg())
        self.assertIn("<polyline", gerar_grafico_svg())


class TestServidor(unittest.TestCase):
    def test_rotas(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        porta = servidor.server_address[1]
        fio = threading.Thread(target=servidor.serve_forever, daemon=True)
        fio.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health") as r:
                health = json.load(r)
            self.assertEqual(health, {"ok": True, "agente": "ara194", "porta": 1940})
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/") as r:
                pagina = r.read().decode("utf-8")
            self.assertIn("Robótica Essencial", pagina)
            self.assertIn("ultrassom frente", pagina)
            corpo = json.dumps({"comandos": [
                {"duracao_s": 1, "pwm_esq": 60, "pwm_dir": 60}]}).encode()
            req = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/simular", data=corpo,
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req) as r:
                resultado = json.load(r)
            self.assertGreater(resultado["distancia_m"], 0)
            corpo_ruim = json.dumps({"comandos": [
                {"duracao_s": 1, "pwm_esq": 999, "pwm_dir": 0}]}).encode()
            req = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/simular", data=corpo_ruim,
                headers={"Content-Type": "application/json"})
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertEqual(ctx.exception.code, 400)
        finally:
            servidor.shutdown()


if __name__ == "__main__":
    unittest.main()

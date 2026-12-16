"""Núcleo do ARA 194 Robótica Essencial.

Simulação local e determinística de um robô de duas rodas
(differential drive): comandos de PWM por motor viram trajetória,
distância, giro, energia e leituras de sensores ultrassônicos numa
sala retangular. Sem hardware, sem rede — é o ensaio antes de ligar
o robô de verdade.
"""
import math
from dataclasses import dataclass, field


class ErroRobo(ValueError):
    pass


@dataclass
class Robo:
    raio_roda_m: float = 0.033       # roda de 66 mm, clássica de kit
    distancia_rodas_m: float = 0.14  # entre os centros das rodas
    rpm_max: float = 200.0           # rotação do motor a 100% de PWM
    bateria_wh: float = 9.6          # pack 7,4 V · 1300 mAh ≈ 9,6 Wh
    potencia_max_w: float = 6.0      # consumo dos dois motores a 100%

    def validar(self):
        if not 0.005 <= self.raio_roda_m <= 0.5:
            raise ErroRobo("raio_roda_m fora da faixa (0,005 a 0,5 m)")
        if not 0.03 <= self.distancia_rodas_m <= 2.0:
            raise ErroRobo("distancia_rodas_m fora da faixa (0,03 a 2 m)")
        if not 1 <= self.rpm_max <= 20000:
            raise ErroRobo("rpm_max fora da faixa (1 a 20000)")
        if self.bateria_wh <= 0 or self.potencia_max_w <= 0:
            raise ErroRobo("bateria_wh e potencia_max_w precisam ser positivos")
        return self

    @property
    def velocidade_max_ms(self):
        """Velocidade linear de cada roda a 100% de PWM, em m/s."""
        return 2 * math.pi * self.raio_roda_m * self.rpm_max / 60.0

    def velocidade_roda(self, pwm):
        return self.velocidade_max_ms * pwm / 100.0


@dataclass
class Pose:
    x: float = 0.0
    y: float = 0.0
    rumo_graus: float = 0.0  # 0 = leste, anti-horário positivo


@dataclass
class Resultado:
    pose_final: Pose
    distancia_m: float
    giro_total_graus: float
    tempo_s: float
    energia_wh: float
    bateria_restante_pct: float
    trajetoria: list = field(default_factory=list)  # [(x, y, rumo_graus)]


def _validar_comandos(comandos):
    if not isinstance(comandos, list) or not comandos:
        raise ErroRobo("comandos precisa ser uma lista não vazia")
    if len(comandos) > 200:
        raise ErroRobo("no máximo 200 comandos por simulação")
    limpos = []
    for i, c in enumerate(comandos, 1):
        if not isinstance(c, dict):
            raise ErroRobo(f"comando {i}: precisa ser um objeto")
        try:
            duracao = float(c["duracao_s"])
            esq = float(c["pwm_esq"])
            dir_ = float(c["pwm_dir"])
        except (KeyError, TypeError, ValueError):
            raise ErroRobo(f"comando {i}: precisa de duracao_s, pwm_esq e pwm_dir numéricos")
        if not 0 < duracao <= 120:
            raise ErroRobo(f"comando {i}: duracao_s entre 0 e 120")
        if not -100 <= esq <= 100 or not -100 <= dir_ <= 100:
            raise ErroRobo(f"comando {i}: PWM entre -100 e 100")
        limpos.append((duracao, esq, dir_))
    return limpos


def simular(robo, comandos, pose_inicial=None):
    """Integra a cinemática diferencial comando a comando (arco exato)."""
    robo.validar()
    pose = Pose(**vars(pose_inicial)) if pose_inicial else Pose()
    resultado = Resultado(pose_final=pose, distancia_m=0.0, giro_total_graus=0.0,
                          tempo_s=0.0, energia_wh=0.0, bateria_restante_pct=100.0)
    resultado.trajetoria.append((round(pose.x, 4), round(pose.y, 4), round(pose.rumo_graus, 2)))
    for duracao, pwm_esq, pwm_dir in _validar_comandos(comandos):
        v_esq = robo.velocidade_roda(pwm_esq)
        v_dir = robo.velocidade_roda(pwm_dir)
        v = (v_esq + v_dir) / 2.0
        omega = (v_dir - v_esq) / robo.distancia_rodas_m  # rad/s
        rumo = math.radians(pose.rumo_graus)
        if abs(omega) < 1e-9:
            pose.x += v * duracao * math.cos(rumo)
            pose.y += v * duracao * math.sin(rumo)
        else:
            raio = v / omega
            rumo_novo = rumo + omega * duracao
            pose.x += raio * (math.sin(rumo_novo) - math.sin(rumo))
            pose.y -= raio * (math.cos(rumo_novo) - math.cos(rumo))
            pose.rumo_graus = math.degrees(rumo_novo) % 360.0
        resultado.distancia_m += abs(v) * duracao
        resultado.giro_total_graus += abs(math.degrees(omega)) * duracao
        resultado.tempo_s += duracao
        # Energia: potência proporcional ao |PWM| médio dos dois motores.
        resultado.energia_wh += (robo.potencia_max_w
                                 * (abs(pwm_esq) + abs(pwm_dir)) / 200.0
                                 * duracao / 3600.0)
        resultado.trajetoria.append((round(pose.x, 4), round(pose.y, 4),
                                     round(pose.rumo_graus, 2)))
    resultado.bateria_restante_pct = max(
        0.0, 100.0 * (1.0 - resultado.energia_wh / robo.bateria_wh))
    return resultado


def distancia_parede(pose, sala, deslocamento_graus=0.0):
    """Distância do sensor ultrassônico até a parede da sala retangular.

    sala: (largura_m, profundidade_m) com origem no canto sudoeste.
    deslocamento_graus: 0 = frente, +90 = esquerda, -90 = direita.
    """
    largura, profundidade = sala
    if largura <= 0 or profundidade <= 0:
        raise ErroRobo("a sala precisa de largura e profundidade positivas")
    ang = math.radians(pose.rumo_graus + deslocamento_graus)
    dx, dy = math.cos(ang), math.sin(ang)
    candidatos = []
    if dx > 1e-9:
        candidatos.append((largura - pose.x) / dx)
    elif dx < -1e-9:
        candidatos.append(-pose.x / dx)
    if dy > 1e-9:
        candidatos.append((profundidade - pose.y) / dy)
    elif dy < -1e-9:
        candidatos.append(-pose.y / dy)
    if not candidatos:
        raise ErroRobo("pose fora da sala")
    return max(0.0, min(candidatos))


def ler_sensores(pose, sala):
    """Três ultrassônicos: frente, esquerda e direita (em metros)."""
    return {
        "frente_m": round(distancia_parede(pose, sala, 0), 3),
        "esquerda_m": round(distancia_parede(pose, sala, 90), 3),
        "direita_m": round(distancia_parede(pose, sala, -90), 3),
    }


def decidir_desvio(sensores, distancia_segura_m=0.25):
    """Política simples de desvio: parede perto à frente → gira para o
    lado mais livre; senão, segue em frente."""
    if sensores["frente_m"] >= distancia_segura_m:
        return {"acao": "seguir", "pwm_esq": 60, "pwm_dir": 60,
                "motivo": f"frente livre ({sensores['frente_m']:.2f} m)"}
    if sensores["esquerda_m"] >= sensores["direita_m"]:
        return {"acao": "girar-esquerda", "pwm_esq": -40, "pwm_dir": 40,
                "motivo": f"parede a {sensores['frente_m']:.2f} m; esquerda mais livre"}
    return {"acao": "girar-direita", "pwm_esq": 40, "pwm_dir": -40,
            "motivo": f"parede a {sensores['frente_m']:.2f} m; direita mais livre"}


# --- Demonstração determinística (referência 2026-12-16) ---
SALA_DEMO = (4.0, 3.0)
POSE_DEMO = Pose(x=0.5, y=0.5, rumo_graus=0.0)
COMANDOS_DEMO = [
    {"duracao_s": 3.0, "pwm_esq": 60, "pwm_dir": 60},    # avança
    {"duracao_s": 0.32, "pwm_esq": -50, "pwm_dir": 50},  # gira ~90° no lugar
    {"duracao_s": 2.0, "pwm_esq": 60, "pwm_dir": 60},    # avança
    {"duracao_s": 1.5, "pwm_esq": 55, "pwm_dir": 65},    # curva suave
    {"duracao_s": 1.0, "pwm_esq": 0, "pwm_dir": 0},      # para e lê sensores
]


def rodar_demo():
    robo = Robo()
    r = simular(robo, COMANDOS_DEMO, POSE_DEMO)
    sensores = ler_sensores(r.pose_final, SALA_DEMO)
    return {
        "sala_m": list(SALA_DEMO),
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
        "trajetoria": r.trajetoria,
    }

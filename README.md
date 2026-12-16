<p align="center">
  <img src="assets/demo.gif" width="820" alt="Robô ciano percorrendo a trajetória em lima dentro da sala de 4 por 3 metros vista de cima">
</p>

<p align="center">
  <img src="assets/logo.svg" width="96" alt="Robô ciano com rodas, ondas de ultrassom e rastro pontilhado">
</p>

<h1 align="center">ARA 194 — Robótica Essencial</h1>

<p align="center"><em>Sensores, motores e primeiros robôs — ensaie a trajetória antes de ligar o hardware.</em></p>

<p align="center">
  <img src="assets/print.png" width="820" alt="Painel escuro ciano: sala vista de cima com a trajetória do robô, cartões de distância, giro e bateria, e os três ultrassônicos em pílulas">
</p>

O **Robótica Essencial** simula um **robô de duas rodas**
(differential drive, o clássico dos kits de robótica): você manda
comandos de **PWM por motor** com duração, e ele integra a
cinemática de verdade — arco exato, não aproximação — devolvendo
**trajetória, distância, giro, energia gasta e bateria restante**.
Três **sensores ultrassônicos** (frente, esquerda, direita) leem as
paredes de uma sala retangular e uma política simples de desvio
decide: segue em frente ou gira para o lado mais livre.

É o agente **194** da família ARA **1xx de Fundamentos &
Aprendizado**: Python só com a biblioteca padrão, servidor apenas em
`127.0.0.1:1940`, zero dependências e zero telemetria. É um ensaio
em software: nenhum motor de verdade é acionado.

## A demonstração

`./bin/ara194 demo` roda cinco comandos fixos numa sala de 4 × 3 m
(avança, gira ~90° no lugar, avança, curva suave e para para ler os
sensores) e imprime sempre os mesmos valores (referência
2026-12-16):

| Medida | Valor |
|---|---|
| Velocidade máxima da roda | **0,691 m/s** (roda de 66 mm, 200 rpm) |
| Pose final | x = **1,512 m**, y = **1,894 m**, rumo **132,9°** |
| Distância rodada | **2,695 m** em 7,82 s |
| Giro total | **132,9°** |
| Energia / bateria | 0,00677 Wh · **99,93%** restantes |
| Ultrassom | frente **1,51 m** · esquerda 2,07 m · direita 1,62 m |
| Decisão de desvio | **seguir** (frente livre) |

A lição embutida: PWM iguais andam reto, PWM diferentes fazem curva
e PWM opostos giram no lugar — é assim que quase todo robô de rodas
se move.

## Como rodar

```sh
./bin/ara194 demo                      # demonstração determinística
./bin/ara194 simular exemplo/robo.json # simula os comandos do arquivo
./bin/ara194 grafico assets/grafico.svg
./bin/ara194 serve                     # painel em http://127.0.0.1:1940
./bin/ara194 --version
```

O arquivo de entrada descreve o robô, a sala e os comandos:

```json
{
  "robo": { "raio_roda_m": 0.033, "distancia_rodas_m": 0.14, "rpm_max": 200 },
  "sala_m": [4.0, 3.0],
  "pose_inicial": { "x": 0.5, "y": 0.5, "rumo_graus": 0 },
  "comandos": [
    { "duracao_s": 3.0, "pwm_esq": 60, "pwm_dir": 60 },
    { "duracao_s": 0.32, "pwm_esq": -50, "pwm_dir": 50 }
  ]
}
```

No painel local, a sala vista de cima é a heroína: ajuste os
sliders de PWM de cada motor e a duração, simule o trecho e veja a
trajetória, os sensores em pílulas e os cartões de distância, giro
e bateria.

## Gráfico

![Trajetória do robô na sala durante a demonstração](assets/grafico.svg)

Gerado pelo próprio código (`./bin/ara194 grafico`), byte a byte
determinístico: o `make check` regenera e faz diff.

## API local

| Rota | O que faz |
|---|---|
| `GET /api/health` | `{"ok":true,"agente":"ara194","porta":1940}` |
| `GET /api/demo` | a demonstração em JSON, com trajetória e sensores |
| `POST /api/simular` | `{"comandos":[...], "robo":{...}, "sala_m":[4,3]}` → pose, energia, sensores, decisão |

## Testes

```sh
make check   # unittest + gráfico com diff + demo + exemplo
```

Os testes cobrem cinemática reta, giro de 90° no lugar, curva e
energia, validação de comandos, distâncias dos ultrassônicos,
política de desvio, demo/gráfico determinísticos e o servidor
(health, página, POST válido e inválido).

## Privacidade

Tudo roda local: o servidor escuta só em `127.0.0.1`, a página não
carrega nada de fora e nenhum dado sai da sua máquina.

## Licença

MIT — veja [LICENSE](LICENSE). Copyright (c) 2026 allyxzs.

"""Página do ARA 194: painel de robô escuro, ciano elétrico,
sensores em pílulas e a sala vista de cima como componente-herói."""

PAGINA_HTML = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 194 · Robótica Essencial</title>
<style>
:root{--fundo:#04141c;--vidro:rgba(8,47,66,.55);--borda:rgba(34,211,238,.3);
--texto:#ecfeff;--muted:#7dd3e8;--ciano:#22d3ee;--lima:#a3e635;--ambar:#fbbf24}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;color:var(--texto);
background:radial-gradient(860px 480px at 88% -10%,#0e4a63 0,transparent 60%),
radial-gradient(640px 420px at -10% 112%,#062a3a 0,transparent 55%),var(--fundo);min-height:100vh}
main{max-width:1120px;margin:0 auto;padding:28px 20px 48px}
nav{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:20px}
.pilula{padding:7px 16px;border-radius:999px;border:1px solid var(--borda);
background:var(--vidro);color:var(--muted);font-size:14px}
.pilula.ativa{background:linear-gradient(135deg,#0891b2,#22d3ee);color:#03222e;font-weight:700;border-color:transparent}
h1{font-size:40px;margin:0 0 4px}h1 .n{color:var(--ciano)}
.sub{color:var(--muted);margin:0 0 24px;font-size:17px}
.grade{display:grid;grid-template-columns:1fr 340px;gap:22px}
@media(max-width:880px){.grade{grid-template-columns:1fr}}
.cartao{background:var(--vidro);border:1px solid var(--borda);border-radius:24px;
padding:20px;backdrop-filter:blur(14px);box-shadow:0 18px 50px rgba(0,0,0,.45)}
canvas{width:100%;border-radius:16px;background:rgba(2,20,28,.85);border:1px solid var(--borda)}
.sensores{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0 4px}
.sensor{flex:1;min-width:100px;text-align:center;padding:12px 8px;border-radius:999px;
border:1px solid var(--borda);background:rgba(8,47,66,.7)}
.sensor b{display:block;font-size:24px;color:var(--ciano)}
.sensor span{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:1px}
.sensor.perto b{color:var(--ambar)}
.numeros{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:14px}
.num{background:rgba(2,20,28,.65);border:1px solid var(--borda);border-radius:18px;padding:14px}
.num b{display:block;font-size:30px;line-height:1.05;color:var(--ciano)}
.num span{color:var(--muted);font-size:13px}
label{display:block;color:var(--muted);font-size:14px;margin:14px 0 6px}
input[type=range]{width:100%;accent-color:var(--ciano)}
.valor{color:var(--texto);font-weight:700}
button{padding:11px 20px;border-radius:999px;border:1px solid var(--borda);cursor:pointer;
background:rgba(8,47,66,.8);color:var(--texto);font-size:15px;font-weight:700;margin-top:16px}
button.primario{background:linear-gradient(135deg,#0891b2,#22d3ee);color:#03222e;border-color:transparent;
box-shadow:0 8px 26px rgba(34,211,238,.4)}
#mensagem{color:var(--muted);min-height:22px}
h2{margin:0 0 6px;font-size:19px}
</style></head><body><main>
<nav><span class="pilula ativa">Painel do robô</span><span class="pilula">Sensores</span>
<span class="pilula">Motores</span><span class="pilula">127.0.0.1:1940 · só local</span></nav>
<h1>ARA <span class="n">194</span> · Robótica Essencial</h1>
<p class="sub">Sensores, motores e primeiros robôs — ensaie a trajetória antes de ligar o hardware.</p>
<div class="grade">
<section>
<div class="numeros">
<div class="num"><b id="distancia">–</b><span>metros rodados</span></div>
<div class="num"><b id="giro">–</b><span>graus de giro</span></div>
<div class="num"><b id="bateria">–</b><span>bateria restante</span></div></div>
<div class="cartao">
<canvas id="sala" width="720" height="540"></canvas>
<div class="sensores">
<div class="sensor" id="s-esq"><b>–</b><span>ultrassom esq.</span></div>
<div class="sensor" id="s-frente"><b>–</b><span>ultrassom frente</span></div>
<div class="sensor" id="s-dir"><b>–</b><span>ultrassom dir.</span></div></div>
<p id="mensagem">Carregando a demonstração…</p>
</div></section>
<aside><section class="cartao"><h2>Comando de motores</h2>
<label>Motor esquerdo (PWM) <span class="valor" id="v-esq">60</span>
<input type="range" id="pwm-esq" min="-100" max="100" value="60"></label>
<label>Motor direito (PWM) <span class="valor" id="v-dir">60</span>
<input type="range" id="pwm-dir" min="-100" max="100" value="60"></label>
<label>Duração (segundos) <span class="valor" id="v-dur">2</span>
<input type="range" id="duracao" min="0.5" max="6" step="0.5" value="2"></label>
<button class="primario" id="simular">Simular trecho</button>
<button id="demo">Voltar à demo</button>
<p style="color:var(--muted);font-size:14px">PWM iguais = reto. Diferentes = curva.
Opostos = gira no lugar. O trecho parte do centro da sala de 4 × 3 m.</p>
</section></aside></div>
<script>
const $=id=>document.getElementById(id);
for(const[id,rotulo]of[['pwm-esq','v-esq'],['pwm-dir','v-dir'],['duracao','v-dur']])
  $(id).addEventListener('input',e=>{$(rotulo).textContent=e.target.value});
function desenhar(d){
const c=$('sala'),ctx=c.getContext('2d');
const [L,P]=d.sala_m,esc=Math.min(c.width/L,c.height/P)*0.92;
const ox=(c.width-L*esc)/2,oy=(c.height-P*esc)/2;
const X=x=>ox+x*esc,Y=y=>c.height-oy-y*esc;
ctx.clearRect(0,0,c.width,c.height);
ctx.strokeStyle='rgba(34,211,238,.18)';ctx.lineWidth=1;
for(let i=0;i<=L;i++){ctx.beginPath();ctx.moveTo(X(i),Y(0));ctx.lineTo(X(i),Y(P));ctx.stroke()}
for(let i=0;i<=P;i++){ctx.beginPath();ctx.moveTo(X(0),Y(i));ctx.lineTo(X(L),Y(i));ctx.stroke()}
ctx.strokeStyle='#22d3ee';ctx.lineWidth=3;ctx.strokeRect(X(0),Y(P),L*esc,P*esc);
ctx.strokeStyle='#a3e635';ctx.lineWidth=4;ctx.lineJoin='round';ctx.beginPath();
d.trajetoria.forEach((p,i)=>i?ctx.lineTo(X(p[0]),Y(p[1])):ctx.moveTo(X(p[0]),Y(p[1])));
ctx.stroke();
const f=d.pose_final,ang=f.rumo_graus*Math.PI/180;
ctx.save();ctx.translate(X(f.x),Y(f.y));ctx.rotate(-ang);
ctx.fillStyle='#22d3ee';ctx.beginPath();
ctx.roundRect(-20,-15,40,30,9);ctx.fill();
ctx.fillStyle='#03222e';ctx.beginPath();
ctx.moveTo(8,-8);ctx.lineTo(18,0);ctx.lineTo(8,8);ctx.closePath();ctx.fill();
ctx.fillStyle='#0e7490';ctx.fillRect(-14,-21,28,7);ctx.fillRect(-14,14,28,7);
ctx.restore();
const s=d.sensores;
for(const[id,v]of[['s-esq',s.esquerda_m],['s-frente',s.frente_m],['s-dir',s.direita_m]]){
  $(id).querySelector('b').textContent=v.toFixed(2)+' m';
  $(id).classList.toggle('perto',v<0.4)}
$('distancia').textContent=d.distancia_m.toFixed(2)+' m';
$('giro').textContent=Math.round(d.giro_total_graus)+'°';
$('bateria').textContent=d.bateria_restante_pct.toFixed(1)+'%';
$('mensagem').textContent='Pose final ('+f.x+', '+f.y+') rumo '+f.rumo_graus+'° · decisão: '
  +d.decisao.acao+' — '+d.decisao.motivo}
async function carregarDemo(){desenhar(await (await fetch('/api/demo')).json())}
$('demo').onclick=carregarDemo;
$('simular').onclick=async()=>{
const r=await fetch('/api/simular',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({comandos:[{duracao_s:Number($('duracao').value),
pwm_esq:Number($('pwm-esq').value),pwm_dir:Number($('pwm-dir').value)}]})});
const d=await r.json();
if(d.erro){$('mensagem').textContent=d.erro;return}
desenhar(d)};
carregarDemo();
</script></main></body></html>
"""

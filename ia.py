#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🧠 IA DESDE CERO — sin librerías, sin internet, sin GPU: solo Python puro.
Aprende de cada texto, lo guarda en cerebro.json y genera texto nuevo.
El conocimiento NO se reinicia: cada palabra que le enseñas queda guardada.

Uso:
  python3 ia.py                          -> chat interactivo (aprende de ti)
  python3 ia.py --entrenar datos/*.txt   -> aprende archivos
  python3 ia.py --entrenar datos/*.txt --pasos 30000   -> 30.000 pasos de entrenamiento
  python3 ia.py --generar 80             -> escribe texto nuevo
  python3 ia.py --aprender "texto..."    -> aprende una frase suelta
  python3 ia.py --stats                  -> qué sabe
  python3 ia.py --olvidar                -> borra el cerebro y empieza de cero
  python3 ia.py --web                    -> chat web en http://localhost:8000
"""
import json
import os
import random
import re
import sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
CEREBRO = os.path.join(BASE, "cerebro.json")
ORDEN = 3  # cuántas palabras mira hacia atrás para predecir la siguiente

RE_PALABRA = re.compile(r"[a-záéíóúñü0-9']+")
VACIAS = {"que", "los", "las", "del", "por", "para", "con", "una", "uno", "unos",
          "unas", "como", "donde", "cuando", "porque", "este", "esta", "eso", "ese",
          "sabes", "sabe", "dime", "puedes", "sobre", "mas", "muy", "sin", "hay"}
RE_FRASE = re.compile(r"(?<=[.!?])\s+|\n+")


class CerebroIA:
    """Modelo de lenguaje por n-gramas con retroceso (backoff), escrito a mano."""

    def __init__(self, silencioso=False):
        self.trans4 = defaultdict(Counter)   # "el sol de" -> {"la": 7}   (contexto de 3)
        self.trans3 = defaultdict(Counter)   # "sol de"    -> {"la": 7}   (contexto de 2)
        self.trans2 = defaultdict(Counter)   # "de"        -> {"la": 7}   (contexto de 1)
        self.inicios = Counter()             # con qué palabras empiezan las frases
        self.palabras = Counter()            # frecuencia de cada palabra
        self.frases = []                     # frases completas (sin duplicados)
        self._vistas = set()                 # para no duplicar frases
        self.caracteres = 0                  # cuántos caracteres ha leído
        self.pasos = 0                       # pasos de entrenamiento acumulados
        self.silencioso = silencioso
        self.cargar()

    # ---------------- persistencia ----------------
    def guardar(self):
        datos = {
            "version": 3,
            "trans4": {k: dict(v) for k, v in self.trans4.items()},
            "trans3": {k: dict(v) for k, v in self.trans3.items()},
            "trans2": {k: dict(v) for k, v in self.trans2.items()},
            "inicios": dict(self.inicios),
            "palabras": dict(self.palabras),
            "frases": self.frases,
            "caracteres": self.caracteres,
            "pasos": self.pasos,
        }
        tmp = CEREBRO + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, CEREBRO)  # guardado atómico: nunca se corrompe
        if not self.silencioso:
            print(f"💾 Guardado en cerebro.json — {len(self.frases)} frases, "
                  f"{len(self.trans3)} patrones, {self.pasos} pasos de entrenamiento.")

    def cargar(self):
        if not os.path.exists(CEREBRO):
            return
        try:
            with open(CEREBRO, encoding="utf-8") as f:
                d = json.load(f)
        except (json.JSONDecodeError, OSError):
            if not self.silencioso:
                print("⚠️  cerebro.json dañado, empiezo de cero.")
            return
        for k, v in d.get("trans4", {}).items():
            self.trans4[k] = Counter(v)
        for k, v in d.get("trans3", {}).items():
            self.trans3[k] = Counter(v)
        for k, v in d.get("trans2", {}).items():
            self.trans2[k] = Counter(v)
        self.inicios = Counter(d.get("inicios", {}))
        self.palabras = Counter(d.get("palabras", {}))
        self.frases = d.get("frases", [])
        self._vistas = set(self.frases)
        self.caracteres = d.get("caracteres", 0)
        self.pasos = d.get("pasos", 0)
        if not self.silencioso:
            print(f"🧠 Cerebro cargado: {len(self.palabras)} palabras · "
                  f"{len(self.frases)} frases · {self.pasos} pasos.")

    # ---------------- aprender ----------------
    def aprender(self, texto, guardar=True, contar=True):
        """Lee un texto y fortalece las conexiones entre palabras. Devuelve frases nuevas."""
        if not texto or not texto.strip():
            return 0
        texto = texto.strip()
        self.caracteres += len(texto)
        nuevas = 0
        for frase in RE_FRASE.split(texto):
            frase = frase.strip(" \t\r\n\"«»“”")
            if len(frase) < 3:
                continue
            palabras = RE_PALABRA.findall(frase.lower())
            if len(palabras) < 3:
                continue

            if frase not in self._vistas:
                self._vistas.add(frase)
                self.frases.append(frase)
                nuevas += 1

            for p in palabras:
                self.palabras[p] += 1
            self.inicios[f"{palabras[0]} {palabras[1]}"] += 1

            # aprende a predecir cada palabra usando 3, 2 y 1 palabra de contexto
            for i in range(len(palabras) - 1):
                sgte = palabras[i + 1]
                self.trans2[palabras[i]][sgte] += 1
                if i >= 1:
                    self.trans3[" ".join(palabras[i - 1:i + 1])][sgte] += 1
                if i >= 2:
                    self.trans4[" ".join(palabras[i - 2:i + 1])][sgte] += 1
                if contar:
                    self.pasos += 1
        if guardar:
            self.guardar()
        return nuevas

    def aprender_archivo(self, ruta):
        with open(ruta, encoding="utf-8") as f:
            texto = f.read()
        n = self.aprender(texto, guardar=False)
        if not self.silencioso:
            print(f"📚 {ruta}: {n} frases nuevas.")
        return n

    def entrenar(self, rutas, pasos_objetivo=0):
        """Aprende archivos. Si se pide un objetivo de pasos, repite el corpus
        (con refuerzo de conexiones) hasta llegar a él."""
        if not rutas:
            print("⚠️  No diste archivos .txt para entrenar.")
            return
        for r in rutas:
            self.aprender_archivo(r)
        if pasos_objetivo > 0:
            textos = []
            for r in rutas:
                with open(r, encoding="utf-8") as f:
                    textos.append(f.read())
            vueltas = 0
            while self.pasos < pasos_objetivo and vueltas < 5000:
                for t in textos:
                    self.aprender(t, guardar=False)
                vueltas += 1
            print(f"🔁 {vueltas} vueltas al corpus hasta alcanzar {self.pasos} pasos.")
        self.guardar()
        self.stats()

    # ---------------- generar ----------------
    def _siguiente(self, palabras):
        """Elige la siguiente palabra usando el contexto más largo que conozca
        (3 palabras -> 2 palabras -> 1 palabra)."""
        for tabla, ctx in ((self.trans4, " ".join(palabras[-3:])),
                           (self.trans3, " ".join(palabras[-2:])),
                           (self.trans2, palabras[-1])):
            opciones = tabla.get(ctx)
            if opciones:
                return random.choices(list(opciones), weights=list(opciones.values()), k=1)[0]
        return None
        # muestreo ponderado por frecuencia: lo más visto es lo más probable
        return random.choices(list(opciones), weights=list(opciones.values()), k=1)[0]

    def _una_frase(self, arranque, limite):
        """Encadena palabras hasta que el modelo no sepa seguir (fin de frase)."""
        palabras = arranque.split()
        while len(palabras) < max(2, limite):
            nxt = self._siguiente(palabras)
            if nxt is None:
                break
            palabras.append(nxt)
            # si entra en bucle ("y y y"), corta la frase
            if len(palabras) > 8 and len(set(palabras[-8:])) <= 3:
                break
        return palabras

    def generar(self, max_palabras=60, semilla=None):
        """Escribe un párrafo de varias frases con lo que ha aprendido."""
        if not self.inicios:
            return "Todavía no sé nada. Enséñame un texto y aprenderé de él."
        frases, total = [], 0
        while total < max_palabras and len(frases) < 4:
            arranque = semilla if (semilla and not frases) else random.choice(list(self.inicios))
            palabras = self._una_frase(arranque, max_palabras - total)
            total += len(palabras)
            if len(palabras) < 2:
                break
            frase = " ".join(palabras)
            frases.append(frase[0].upper() + frase[1:])
        return ". ".join(frases) + "."

    # ---------------- conversar ----------------
    def responder(self, pregunta):
        q = pregunta.lower().strip()
        qw = set(RE_PALABRA.findall(q))
        if qw & {"hola", "buenas", "hey", "saludos", "buen"}:
            return (f"¡Hola! Ya aprendí {len(self.frases)} frases y {len(self.trans4)} "
                    f"patrones. Cuéntame algo nuevo y lo guardaré para siempre.")
        if qw & {"quien", "quién"} and qw & {"eres", "sos", "soy"}:
            return ("Soy una IA creada desde cero en Python puro, sin librerías de IA. "
                    "Aprendo de cada texto que me das y lo guardo en mi cerebro.")
        if "gracias" in qw:
            return "¡De nada! Cada frase que me enseñas me hace un poco más listo."
        if qw & {"adios", "adiós", "chau"}:
            return "¡Hasta luego! Todo lo aprendido queda guardado en cerebro.json."
        # recuerda la frase más parecida: las palabras raras valen más que "el/de/la"
        claves = {w for w in qw if w not in VACIAS and len(w) > 2}
        mejor, puntos = None, 0.0
        for f in reversed(self.frases[-5000:]):
            if f.lower().strip(" .!?¿¡") == q.strip(" .!?¿¡"):
                continue  # no repetir la pregunta tal cual
            comunes = claves & set(RE_PALABRA.findall(f.lower()))
            if not comunes:
                continue
            # peso inverso a la frecuencia: "cometa" pesa más que "mundo"
            peso = sum(1.0 / max(1, self.palabras.get(w, 1)) for w in comunes) + 0.1 * len(comunes)
            if peso > puntos:
                mejor, puntos = f, peso
        if mejor:
            return mejor
        # si no sabe, improvisa con lo aprendido
        return self.generar(25)

    # ---------------- utilidades ----------------
    def stats(self):
        print("\n🧠 ESTADÍSTICAS DEL CEREBRO")
        print(f"   Palabras conocidas      : {len(self.palabras)}")
        print(f"   Patrones de 3 palabras  : {len(self.trans4)}")
        print(f"   Patrones de 2 palabras  : {len(self.trans3)}")
        print(f"   Patrones de 1 palabra   : {len(self.trans2)}")
        print(f"   Frases aprendidas       : {len(self.frases)}")
        print(f"   Caracteres leídos       : {self.caracteres}")
        print(f"   Pasos de entrenamiento  : {self.pasos}")
        print(f"   Tamaño en disco         : "
              f"{os.path.getsize(CEREBRO) if os.path.exists(CEREBRO) else 0} bytes")
        if self.palabras:
            top = [p for p, _ in self.palabras.most_common(10)]
            print(f"   Top 10 palabras         : {top}")


# ---------------- modo chat en la terminal ----------------
def modo_chat():
    ia = CerebroIA()
    print("\n🤖 IA DESDE CERO. Escríbeme: aprendo de todo lo que me digas.")
    print("   /generar  /stats  /guardar  /salir   (el resto es conversación)\n")
    while True:
        try:
            entrada = input("Tú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not entrada:
            continue
        cmd = entrada.lower()
        if cmd in ("/salir", "salir", "exit", "quit"):
            break
        if cmd == "/generar":
            print(f"🤖 {ia.generar(60)}")
        elif cmd == "/stats":
            ia.stats()
        elif cmd == "/guardar":
            ia.guardar()
        else:
            respuesta = ia.responder(entrada)      # primero contesta con lo que ya sabe
            ia.aprender(entrada, guardar=False)    # luego aprende de ti
            print(f"🤖 {respuesta}")
    ia.guardar()
    print("👋 Hasta luego. Todo lo que aprendí quedó guardado.")


# ---------------- modo chat en el navegador (servidor HTTP a mano) ----------------
def modo_web(puerto=8000):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import urllib.parse

    ia = CerebroIA()

    HTML = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>IA desde Cero</title>
<style>
  *{box-sizing:border-box}
  body{font-family:system-ui,-apple-system,sans-serif;background:#0b1220;color:#e2e8f0;margin:0;padding:16px}
  header{text-align:center;margin-bottom:8px}
  h1{margin:4px 0;font-size:1.6rem}
  .sub{opacity:.7;font-size:.9rem;margin:0 0 12px}
  #chat{max-width:720px;margin:0 auto 12px;min-height:50vh}
  .msg{padding:10px 14px;border-radius:16px;margin:8px 0;max-width:85%;line-height:1.45;
       white-space:pre-wrap;word-wrap:break-word}
  .yo{background:#2563eb;color:#fff;margin-left:auto}
  .ia{background:#1e293b;border:1px solid #334155}
  .bar{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-bottom:12px}
  .bar button{background:#334155;font-weight:500;padding:8px 14px}
  #caja{display:flex;gap:8px;max-width:720px;margin:0 auto;position:sticky;bottom:8px}
  input{flex:1;padding:13px;border-radius:12px;border:1px solid #334155;background:#111827;
        color:#e2e8f0;font-size:16px;outline:none}
  input:focus{border-color:#22c55e}
  button{padding:13px 18px;border-radius:12px;border:none;background:#22c55e;color:#04240f;
         font-weight:700;cursor:pointer;font-size:15px}
  button:hover{filter:brightness(1.08)}
</style></head><body>
<header>
  <h1>🧠 IA desde Cero</h1>
  <p class="sub">Python puro · sin librerías · aprende y guarda cada texto</p>
</header>
<div class="bar">
  <button onclick="cmd('/generar')">✨ Generar</button>
  <button onclick="cmd('/stats')">📊 Stats</button>
</div>
<div id="chat"></div>
<div id="caja">
  <input id="in" placeholder="Enséñame algo o pregúntame..." autofocus
         onkeydown="if(event.key==='Enter')enviar()">
  <button onclick="enviar()">Enviar</button>
</div>
<script>
const chat=document.getElementById('chat'), inp=document.getElementById('in');
function burbuja(t,cl){const d=document.createElement('div');d.className='msg '+cl;
  d.textContent=t;chat.appendChild(d);window.scrollTo(0,document.body.scrollHeight);}
async function pedir(t){const r=await fetch('/chat?texto='+encodeURIComponent(t));
  return (await r.json()).respuesta;}
async function enviar(){const t=inp.value.trim();if(!t)return;burbuja(t,'yo');inp.value='';
  burbuja('...','ia');
  const b=await pedir(t);chat.lastChild.textContent=b;
  window.scrollTo(0,document.body.scrollHeight);}
async function cmd(c){burbuja(c,'yo');burbuja(await pedir(c),'ia');}
burbuja('¡Hola! Soy una IA desde cero. Enséñame un texto: lo aprendo y lo guardo para siempre.','ia');
</script></body></html>"""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if u.path == "/":
                cuerpo = HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)
            elif u.path == "/chat":
                q = urllib.parse.parse_qs(u.query).get("texto", [""])[0]
                cmd = q.lower().strip()
                if cmd == "/generar":
                    resp = ia.generar(60)
                elif cmd == "/stats":
                    resp = (f"Sé {len(ia.frases)} frases, {len(ia.palabras)} palabras y "
                            f"{len(ia.trans4)} patrones. Total {ia.pasos} pasos de entrenamiento.")
                else:
                    resp = ia.responder(q)         # contesta con lo aprendido
                    ia.aprender(q, guardar=False)  # y guarda lo que le dijiste
                cuerpo = json.dumps({"respuesta": resp}, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, *a):
            pass

    servidor = ThreadingHTTPServer(("0.0.0.0", puerto), Handler)
    print(f"🌐 Chat web en http://0.0.0.0:{puerto} — abre esa dirección en tu navegador.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\n💾 Guardando lo aprendido...")
        ia.guardar()


# ---------------- programa principal ----------------
def main():
    args = sys.argv[1:]
    if not args:
        modo_chat()
        return

    if "--web" in args:
        i = args.index("--web")
        puerto = int(args[i + 1]) if len(args) > i + 1 and args[i + 1].isdigit() else 8000
        modo_web(puerto)
        return

    if "--olvidar" in args:
        if os.path.exists(CEREBRO):
            os.remove(CEREBRO)
            print("🧽 Cerebro borrado. Empiezo de cero.")
        else:
            print("No había nada guardado.")
        return

    if "--entrenar" in args:
        i = args.index("--entrenar")
        resto = args[i + 1:]
        pasos = 0
        rutas = []
        j = 0
        while j < len(resto):
            if resto[j] == "--pasos" and j + 1 < len(resto) and resto[j + 1].isdigit():
                pasos = int(resto[j + 1])
                j += 2
                continue
            if not resto[j].startswith("--"):
                rutas.append(resto[j])
            j += 1
        ia = CerebroIA()
        ia.entrenar(rutas, pasos)
        return

    if "--generar" in args:
        i = args.index("--generar")
        n = int(args[i + 1]) if len(args) > i + 1 and args[i + 1].isdigit() else 60
        print(CerebroIA().generar(n))
        return

    if "--aprender" in args:
        i = args.index("--aprender")
        texto = " ".join(args[i + 1:])
        ia = CerebroIA()
        n = ia.aprender(texto)
        print(f"✅ Aprendí {n} frase(s) nueva(s). Total: {len(ia.frases)} frases.")
        return

    if "--stats" in args:
        CerebroIA().stats()
        return

    print(__doc__)


if __name__ == "__main__":
    main()

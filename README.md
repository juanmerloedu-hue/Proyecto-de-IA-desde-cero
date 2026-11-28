# 🧠 IA desde cero — sin librerías, sin internet, sin GPU

Una inteligencia artificial escrita **desde cero en Python puro**. No usa NumPy, ni PyTorch, ni TensorFlow, ni ninguna API. Solo la biblioteca estándar de Python.

Aprende de cada texto que le das, **lo guarda en disco** y genera texto nuevo con lo aprendido. Cada vez que hablas con ella, se vuelve un poco más lista.

```
Tú:  hablame del mar
IA:  El mar canta y el mundo entero escucha su canción eterna.
```

---

## 🚀 Cómo empezar

```bash
# 1. Entrenar desde cero con 30.000 pasos (crea cerebro.json)
./entrenar.sh

# 2. Hablar con la IA en la terminal (aprende de todo lo que escribas)
python3 ia.py

# 3. O usar el chat web
python3 ia.py --web        # abre http://localhost:8000
```

No hay que instalar nada: **solo Python 3**.

---

## 🧩 Qué sabe hacer

| Comando | Acción |
|---|---|
| `python3 ia.py` | Chat interactivo. Aprende de cada mensaje y lo guarda |
| `python3 ia.py --entrenar datos/*.txt` | Aprende uno o varios archivos de texto |
| `python3 ia.py --entrenar datos/*.txt --pasos 30000` | 30.000 pasos de entrenamiento (refuerza patrones) |
| `python3 ia.py --generar 80` | Genera un párrafo nuevo de hasta 80 palabras |
| `python3 ia.py --aprender "texto..."` | Aprende una frase suelta |
| `python3 ia.py --stats` | Muestra todo lo que sabe |
| `python3 ia.py --web` | Chat en el navegador |
| `python3 ia.py --olvidar` | Borra el cerebro y empieza de cero |
| `python3 pruebas.py` | Ejecuta las 11 pruebas automáticas |

Dentro del chat: `/generar`, `/stats`, `/guardar`, `/salir`.

---

## 🧠 Cómo funciona (la parte interesante)

### 1. Aprender = contar conexiones entre palabras
La IA no "entiende": **mide**. Para cada grupo de 3 palabras guarda qué palabra vino después:

```
"el sol brilla"  ->  "en"     (1 vez)
"en el cielo"    ->  "azul"   (1 vez)
"el mar canta"   ->  "y"      (1 vez)
```

También guarda las conexiones con 2 palabras y con 1 palabra. Eso son **tres niveles de memoria**:

| Nivel | Clave | Ventaja |
|---|---|---|
| 3 palabras | `el sol brilla` → `en` | Muy preciso, muy coherente |
| 2 palabras | `sol brilla` → `en` | Buen equilibrio |
| 1 palabra | `brilla` → `en` | Nunca se queda sin ideas |

Al generar, intenta el contexto más largo que conoce y **retrocede** al más corto si no lo tiene (*backoff*). Así nunca se bloquea.

### 2. Generar = elegir con probabilidad
No elige siempre la palabra más frecuente (sería repetitiva). Hace un **muestreo ponderado**: si `"brilla"` apareció 7 veces detrás de `"el sol"` y `"cae"` 3 veces, `"brilla"` sale más, pero `"cae"` también puede salir. Eso hace el texto variado y creativo.

### 3. Guardar = su memoria a largo plazo
Todo se guarda en `cerebro.json`:

```json
{
  "trans4": {"el sol brilla": {"en": 7}},
  "trans3": {"sol brilla":    {"en": 7}},
  "trans2": {"brilla":        {"en": 7}},
  "palabras": {"sol": 42, "mar": 31},
  "frases": ["El sol brilla en el cielo azul."],
  "pasos": 30412
}
```

Se guarda con **escritura atómica** (archivo temporal + `os.replace`), así que si se corta la luz a mitad de guardado el cerebro **no se corrompe**. Y si el archivo está dañado, la IA arranca de cero en vez de fallar.

### 4. Responder = buscar recuerdos
Cuando le preguntas algo, busca en sus frases la que comparte más **palabras clave** contigo, dando más peso a las palabras raras (`cometa` vale más que `mundo`). Si no encuentra nada, improvisa con lo que aprendió. Y **después** de responder, aprende tu frase.

---

## 🔢 Los 30.000 pasos

`--pasos 30000` significa: repite el corpus hasta acumular **30.000 actualizaciones de pesos** (una por cada par *contexto → palabra siguiente*). Con el corpus incluido son ~18 vueltas al texto.

```
🔁 18 vueltas al corpus hasta alcanzar 30571 pasos.
💾 Guardado — 177 frases, 1324 patrones, 30571 pasos de entrenamiento.
```

Es entrenamiento real (refuerzo de frecuencias), rápido (menos de 1 segundo) y se acumula: si mañana entrenas otras 30.000, el cerebro conserva ambos aprendizajes.

---

## 📚 Corpus incluido

| Archivo | Contenido |
|---|---|
| `datos/cuentos.txt` | Cuentos infantiles originales |
| `datos/ciencia.txt` | Astronomía, agua, plantas, cerebro |
| `datos/poemas.txt` | Poemas sobre el mar, la montaña, la noche |

Puedes añadir cualquier `.txt` (libros, tus apuntes, tus chats) y entrenar con él.

---

## 📈 Ejemplo de evolución

| Momento | Palabras | Patrones | Pasos | Calidad |
|---|---|---|---|---|
| Recién creada | 0 | 0 | 0 | No sabe nada |
| 1 frase | 5 | 4 | 4 | Repite tu frase |
| Corpus completo | 719 | 1559 | 30.000+ | Frases coherentes |
| Tras 100 mensajes tuyos | ~1000 | ~2500 | 30.000+ | Habla de tus temas |

---

## ⚠️ Lo que esta IA **no** es

Es un modelo de lenguaje por n-gramas, no una red neuronal profunda. No razona ni comprende: **imita los patrones de lo que leyó**. Con un corpus pequeño comete errores gramaticales, y eso es parte de ver la IA "desde cero": aquí no hay magia, solo conteo, probabilidad y memoria.

Si quieres el siguiente nivel (red neuronal con retropropagación escrita también a mano), se puede añadir encima de este mismo `cerebro.json`.

---

## 🗂️ Estructura

```
ia.py            # TODO el cerebro (aprender, generar, responder, chat, web)
pruebas.py       # 11 pruebas automáticas
entrenar.sh      # entrenamiento de 30.000 pasos
datos/           # corpus de entrenamiento
cerebro.json     # memoria de la IA (se crea sola)
```

Hecho con Python puro. Sin dependencias. Sin excusas. 🐍

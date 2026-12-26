# AI Copilot MVP

MVP de asistente virtual desarrollado en Python con **gpt-oss-120b** y **Streamlit**.
Está pensado para ayudar con tareas diarias, búsquedas rápidas y estudio.

**Autor:** Javier Gamez

## Stack tecnológico

* **Lenguaje:** Python 3.10+
* **Modelo:** gpt-oss-120b (`openai/gpt-oss-120b`) a través de Groq.
    * *Por qué Groq:* su inferencia es de muy baja latencia, algo clave para que el chat se sienta fluido.
* **Interfaz:** Streamlit.
    * *Por qué Streamlit:* permite iterar rápido y guardar el estado de la sesión sin complicaciones.
* **Robustez:** `tenacity` para los reintentos con espera creciente.

## Funciones

* Respuestas que aparecen conforme se generan.
* Sugerencias para empezar una conversación.
* Notas y pendientes que se ven en la barra lateral, se pueden borrar y el asistente puede consultar.
* Botón para reintentar cuando falla una respuesta.
* Descarga de la conversación en Markdown.

| Comando | Qué hace |
| --- | --- |
| `/nota texto` | Guarda una nota |
| `/recordatorio texto` | Agrega un pendiente (no envía avisos) |
| `/lista` | Muestra lo guardado |
| `/busqueda pregunta` | Pide una respuesta corta y directa |
| `/ayuda` | Muestra la guía |

## Configuración del modelo

Los parámetros están definidos en [`services/llm.py`](services/llm.py):

| Parámetro | Valor | Motivo |
| --- | --- | --- |
| `temperature` | 0.7 | Equilibrio entre creatividad y coherencia |
| `max_completion_tokens` | 2048 | Incluye el razonamiento interno del modelo |
| `reasoning_effort` | low | Respuestas más rápidas |
| `top_p` | 1.0 | Muestreo estándar |
| `seed` | 42 | Respuestas más reproducibles |
| `timeout` | 12 s | Evita que la app se quede colgada |
| Reintentos | 2 (3 intentos en total) | Espera exponencial; ante fallos de conexión, límite de uso o errores 5xx |

El modelo se puede cambiar con la variable `MODEL_NAME`.

## Cómo funciona la conversación

1. **System prompt:** define al asistente y limita su alcance a tareas, búsqueda y educación. En cada turno recibe la fecha y lo que se ha guardado.
2. **Memoria corta:** una ventana deslizante de los últimos **5 turnos**.
3. **Comandos locales:** `/nota`, `/recordatorio`, `/lista` y `/ayuda` se resuelven en la app, sin gastar tokens.
4. **Sanitización:** se eliminan los espacios sobrantes y los caracteres invisibles.
5. **Límite de sesión:** 20 mensajes al modelo por conversación.
6. **Errores:** la app explica qué pasó (clave, modelo, límite de uso) y permite reintentar.

## Limitaciones

* Las notas y pendientes duran lo que dura la sesión del navegador; descarga la conversación para conservarlas.
* Los pendientes no envían avisos.
* No hay búsqueda en internet.

## Instalación y uso

1. Clona el repositorio:

   ```bash
   git clone https://github.com/Javier-Gamez/ai-copilot-mvp.git
   cd ai-copilot-mvp
   ```

2. Instala las dependencias:

   ```bash
   pip install -r requirements.txt
   ```

3. Crea tu archivo `.env` a partir de `.env.example` y escribe tu clave de [Groq](https://console.groq.com/):

   ```
   GROQ_API_KEY=tu_clave
   ```

4. Ejecuta la app:

   ```bash
   streamlit run app/web.py
   ```

   Ejecútalo desde la carpeta raíz para que se aplique el tema de `.streamlit/config.toml`.

## Pruebas

Las pruebas con `pytest` cubren el truncado del historial, la sanitización, los comandos, el límite de turnos, la respuesta en streaming y el manejo de errores. No necesitan clave de API ni conexión, porque usan un cliente falso.

```bash
pytest tests/
```

## Estructura

```
ai-copilot-mvp/
├── app/web.py              # Interfaz de Streamlit
├── core/
│   ├── conversation.py     # Sesión, historial e intents
│   └── prompting.py        # System prompt, sanitización y truncado
├── services/llm.py         # Cliente de Groq con reintentos y respaldo
├── tests/                  # Pruebas unitarias
├── .env.example
└── requirements.txt
```

# AI Copilot MVP

MVP de asistente virtual desarrollado en Python con **Llama 3.3** y **Streamlit**.
Está pensado para ayudar con tareas diarias, búsquedas rápidas y estudio.

**Autor:** Javier Gamez

## Stack tecnológico

* **Lenguaje:** Python 3.10+
* **Modelo:** Llama 3.3 70B (`llama-3.3-70b-versatile`) a través de Groq.
    * *Por qué Groq:* su inferencia es de muy baja latencia, algo clave para que el chat se sienta fluido.
* **Interfaz:** Streamlit.
    * *Por qué Streamlit:* permite iterar rápido y guardar el estado de la sesión sin complicaciones.
* **Robustez:** `tenacity` para los reintentos con espera creciente.

## Configuración del modelo

Los parámetros están definidos de forma explícita en [`services/llm.py`](services/llm.py):

| Parámetro | Valor | Motivo |
| --- | --- | --- |
| `temperature` | 0.7 | Equilibrio entre creatividad y coherencia |
| `max_tokens` | 512 | Respuestas concisas y costo controlado |
| `top_p` | 1.0 | Muestreo estándar |
| `seed` | 42 | Respuestas más reproducibles |
| `timeout` | 12 s | Evita que la app se quede colgada |
| Reintentos | 2 (3 intentos en total) | Espera exponencial de 2 a 10 s; solo ante fallos de conexión o límite de uso |

El modelo se puede cambiar con la variable `MODEL_NAME`.

## Cómo funciona la conversación

1. **System prompt:** define al asistente como útil, empático y limitado a tres áreas: tareas, búsqueda y educación.
2. **Memoria corta:** una ventana deslizante de los últimos **5 turnos** (usuario y asistente) mantiene el contexto reciente sin gastar tokens de más.
3. **Intents:** los mensajes que empiezan con `/nota`, `/recordatorio` o `/busqueda` añaden una instrucción interna para el modelo.
4. **Sanitización:** se eliminan los espacios sobrantes y los caracteres invisibles del mensaje.
5. **Límite de sesión:** 20 turnos por conversación.
6. **Respaldo ante errores:** si el modelo falla, la app muestra un mensaje claro en lugar de romperse.

La barra lateral muestra la **latencia** y los **tokens** del último turno.

## Limitaciones

* `/nota` y `/recordatorio` **no guardan nada**: el modelo solo simula la acción. Todavía no hay base de datos ni recordatorios reales.
* No hay búsqueda en internet; `/busqueda` solo pide una respuesta breve y directa.
* La memoria dura lo que dura la sesión del navegador.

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

## Pruebas

Hay 15 pruebas con `pytest` que cubren el truncado del historial, la sanitización, los intents, el límite de turnos y el manejo de errores. No necesitan clave de API ni conexión, porque usan un cliente falso.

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

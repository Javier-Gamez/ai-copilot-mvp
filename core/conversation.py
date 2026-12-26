from typing import Any, Callable, Dict, List, Optional, Tuple

from services.llm import get_llm_client
from core.prompting import build_context, build_messages, sanitize_input

# Comandos que se resuelven en la app, sin llamar al modelo
SAVE_COMMANDS = {"/nota": "Nota", "/recordatorio": "Pendiente"}

HELP_TEXT = """**Comandos disponibles**

- `/nota texto`: guarda una nota.
- `/recordatorio texto`: lo agrega a tus pendientes (no envía avisos).
- `/lista`: muestra lo que has guardado.
- `/busqueda pregunta`: respuesta corta y directa.
- `/ayuda`: muestra esta guía."""


class ConversationSession:
    def __init__(self, max_turns: int = 20):
        # Historial completo de la sesión (User + Assistant)
        self.history: List[Dict[str, str]] = []
        # Notas y pendientes guardados por el usuario
        self.items: List[Dict[str, Any]] = []
        self._next_id = 1
        # Solo cuentan los turnos que llaman al modelo
        self.turn_count = 0
        self.max_turns = max_turns

    @property
    def limit_reached(self) -> bool:
        return self.turn_count >= self.max_turns

    def handle_input(
        self, user_input: str, on_text: Optional[Callable[[str], None]] = None
    ) -> Dict[str, Any]:
        """
        Procesa el input del usuario, gestiona intents y llama al LLM.
        Si se pasa 'on_text', recibe la respuesta parcial conforme se genera.
        """
        text = sanitize_input(user_input)
        if not text:
            return self._result(False, "Escribe un mensaje.", error="Mensaje vacío")

        command, argument = self._split_command(text)

        # 1. Comandos locales: no gastan tokens ni turnos
        local_reply = self._run_local_command(command, argument)
        if local_reply is not None:
            self._update_history(text, local_reply)
            return self._result(True, local_reply, local=True)

        # 2. Límite de turnos y mensaje de cierre
        if self.limit_reached:
            return self._result(
                False,
                "Has alcanzado el límite de mensajes por sesión (Demo). Por favor, reinicia el chat.",
                limit_reached=True,
            )

        # 3. Construir mensajes usando lógica de prompting (core/prompting.py)
        messages = build_messages(
            self.history, self._process_intents(text), build_context(self.items)
        )

        # 4. Llamar al servicio LLM (services/llm.py)
        try:
            client = get_llm_client()
        except ValueError as e:
            # Falta la clave de API: se avisa en la interfaz en lugar de romper la app
            return self._result(False, str(e), error="Configuración incompleta")

        if on_text:
            response = client.generate_response(messages, on_text=on_text)
        else:
            response = client.generate_response(messages)

        # 5. Si fue exitoso, actualizamos el historial
        if response["success"]:
            self._update_history(text, response["content"])
            self.turn_count += 1

        return response

    @staticmethod
    def _split_command(text: str) -> Tuple[str, str]:
        """Separa '/comando resto'. Si no es un comando, devuelve ('', text)."""
        if not text.startswith("/"):
            return "", text
        parts = text.split(maxsplit=1)
        argument = parts[1] if len(parts) > 1 else ""
        return parts[0].lower(), argument

    def _run_local_command(self, command: str, argument: str) -> Optional[str]:
        """Devuelve la respuesta de un comando local, o None si le toca al modelo."""
        if command in SAVE_COMMANDS:
            kind = SAVE_COMMANDS[command]
            if not argument:
                return f"Falta el texto. Ejemplo: `{command} entregar la práctica el viernes`"
            self.add_item(kind, argument)
            return f"**{kind} guardada:** {argument}" if kind == "Nota" else f"**Pendiente guardado:** {argument}"
        if command == "/lista":
            if not self.items:
                return "Todavía no has guardado nada."
            return "\n".join(f"- **{i['kind']}:** {i['text']}" for i in self.items)
        if command == "/ayuda":
            return HELP_TEXT
        if command == "/busqueda" and not argument:
            return "Falta la pregunta. Ejemplo: `/busqueda qué es una API REST`"
        return None

    def _process_intents(self, text: str) -> str:
        """
        Detecta los intents que sí van al modelo y le indica cómo responder.
        """
        command, argument = self._split_command(text)

        if command == "/busqueda":
            return f"[SISTEMA: El usuario hace una BÚSQUEDA RÁPIDA. Sé directo, usa bullet points y no des cháchara]. Consulta: {argument}"

        # Flujo por defecto
        return text

    def add_item(self, kind: str, text: str):
        self.items.append({"id": self._next_id, "kind": kind, "text": text})
        self._next_id += 1

    def remove_item(self, item_id: int):
        self.items = [i for i in self.items if i["id"] != item_id]

    def export_markdown(self) -> str:
        """Conversación y elementos guardados, para descargarlos."""
        lines = ["# Conversación con AI Copilot", ""]
        for msg in self.history:
            author = "Tú" if msg["role"] == "user" else "AI Copilot"
            lines += [f"**{author}:**", "", msg["content"], ""]
        if self.items:
            lines += ["## Guardado", ""]
            lines += [f"- {i['kind']}: {i['text']}" for i in self.items]
        return "\n".join(lines)

    def _update_history(self, user_text: str, assistant_text: str):
        """
        Guarda el par de mensajes en el historial de la sesión.
        """
        self.history.append({"role": "user", "content": user_text})
        self.history.append({"role": "assistant", "content": assistant_text})

    @staticmethod
    def _result(success: bool, content: str, **extra) -> Dict[str, Any]:
        """Respuesta con la misma forma que la del servicio LLM."""
        return {
            "success": success,
            "content": content,
            "latency": 0.0,
            "tokens_in": 0,
            "tokens_out": 0,
            **extra,
        }

    def reset(self):
        """Limpia la conversación. Las notas y pendientes se conservan."""
        self.history = []
        self.turn_count = 0

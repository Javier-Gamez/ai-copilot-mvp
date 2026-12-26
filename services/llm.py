import os
import time
import logging
from typing import Any, Callable, Dict, List, Optional

from dotenv import load_dotenv
from groq import Groq, APIConnectionError, RateLimitError, APIStatusError, InternalServerError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)

# Cargar variables de entorno
load_dotenv()

# Configuración de Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuración por defecto para el control explícito de parámetros
DEFAULT_PARAMS = {
    "temperature": 0.7,
    "max_completion_tokens": 2048,  # incluye el razonamiento interno del modelo
    "top_p": 1.0,
    "seed": 42,
    "model": os.getenv("MODEL_NAME", "openai/gpt-oss-120b")
}

# Mensajes para la persona según el código HTTP
ERROR_MESSAGES = {
    401: "La clave de Groq no es válida. Revisa GROQ_API_KEY en tu archivo .env.",
    404: "El modelo configurado no está disponible. Revisa MODEL_NAME en tu archivo .env.",
    413: "El mensaje es demasiado largo. Intenta con uno más corto.",
    429: "Se alcanzó el límite de uso de Groq. Espera un momento e intenta de nuevo.",
}
GENERIC_ERROR = "No pude obtener una respuesta. Intenta de nuevo en unos segundos."


class LLMService:
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY no encontrada en variables de entorno.")

        # Los reintentos los controla tenacity; se desactivan los del SDK para no duplicarlos
        self.client = Groq(api_key=self.api_key, max_retries=0)

    # Timeout de 12 s, 2 reintentos (3 intentos totales) con espera exponencial.
    # Solo se reintenta ante fallos de conexión, límite de uso o errores 5xx.
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((APIConnectionError, RateLimitError, InternalServerError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )
    def _make_api_call(self, messages: List[Dict[str, str]], **kwargs) -> Any:
        """
        Abre la respuesta en streaming, protegida con lógica de reintento.
        """
        params = {**DEFAULT_PARAMS, **kwargs}

        # Los modelos gpt-oss razonan antes de responder: en bajo responden más rápido
        if params["model"].startswith("openai/gpt-oss"):
            params.setdefault("reasoning_effort", "low")

        return self.client.chat.completions.create(
            messages=messages, stream=True, timeout=12.0, **params
        )

    def generate_response(
        self,
        messages: List[Dict[str, str]],
        on_text: Optional[Callable[[str], None]] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Método público principal.
        Junta la respuesta, avisa cada avance por 'on_text' y activa el respaldo si falla.
        """
        start_time = time.time()
        content = ""
        usage = None
        model = None

        try:
            for chunk in self._make_api_call(messages, **kwargs):
                model = chunk.model or model
                # Groq manda el consumo en el último fragmento
                x_groq = getattr(chunk, "x_groq", None)
                usage = getattr(x_groq, "usage", None) or getattr(chunk, "usage", None) or usage

                if chunk.choices and chunk.choices[0].delta.content:
                    content += chunk.choices[0].delta.content
                    if on_text:
                        on_text(content)

        except APIStatusError as e:
            logger.error(f"Error del proveedor: {e.status_code} - {e.message}")
            return self._fallback_response(
                ERROR_MESSAGES.get(e.status_code, GENERIC_ERROR),
                f"Error del proveedor: {e.status_code}",
            )

        except Exception as e:
            # Sin conexión, timeout tras los reintentos, etc.
            logger.error(f"Error inesperado o Timeout agotado: {str(e)}")
            return self._fallback_response(GENERIC_ERROR, "El sistema no responde (Timeout/Error)")

        if not content.strip():
            return self._fallback_response(GENERIC_ERROR, "El modelo devolvió una respuesta vacía")

        return {
            "success": True,
            "content": content,
            "latency": round(time.time() - start_time, 2),
            "tokens_in": usage.prompt_tokens if usage else 0,
            "tokens_out": usage.completion_tokens if usage else 0,
            "model": model
        }

    def _fallback_response(self, content: str, error_msg: str) -> Dict[str, Any]:
        """
        Fallback claro y útil ante errores.
        """
        return {
            "success": False,
            "content": content,
            "latency": 0.0,
            "tokens_in": 0,
            "tokens_out": 0,
            "error": error_msg
        }


_llm_client: Optional[LLMService] = None


def get_llm_client() -> LLMService:
    """
    Devuelve el cliente compartido y lo crea la primera vez que se pide.
    Así, importar este módulo no exige tener GROQ_API_KEY (útil para las pruebas).
    """
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMService()
    return _llm_client


# Bloque simple para probar este archivo directamente (python services/llm.py)
if __name__ == "__main__":
    print("Probando conexión con Groq...")
    test_msgs = [{"role": "user", "content": "Hola, ¿estás funcionando?"}]
    result = get_llm_client().generate_response(test_msgs)
    print(result)

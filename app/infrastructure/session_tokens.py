"""Adaptador: sesión del administrador como cookie firmada con HMAC-SHA256.

El token es `<expira>.<firma>`, donde `expira` es un timestamp Unix. No guarda datos del
usuario: solo prueba que quien lo presenta inició sesión. Al no guardar estado en el
servidor, cualquier réplica de la API puede validarlo (proceso sin estado).
"""

import hashlib
import hmac
import time


def _firmar(expira: str, secreto: str) -> str:
    return hmac.new(secreto.encode(), expira.encode(), hashlib.sha256).hexdigest()


class HmacSesiones:
    def __init__(self, secreto: str, horas: int):
        self._secreto = secreto
        self._horas = horas

    def emitir(self) -> str:
        expira = str(int(time.time()) + self._horas * 3600)
        return f"{expira}.{_firmar(expira, self._secreto)}"

    def es_vigente(self, token: str | None) -> bool:
        if not token:
            return False
        expira, _, firma = token.partition(".")
        if not expira.isdigit() or not firma:
            return False
        esperada = _firmar(expira, self._secreto)
        if not hmac.compare_digest(firma.encode(), esperada.encode()):
            return False
        return int(expira) > time.time()

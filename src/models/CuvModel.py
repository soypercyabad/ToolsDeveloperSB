from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional

class CUVComponent(Enum):
    """Enumeración para los componentes del CUV"""
    DISPOSITIVO = "dispositivo"
    PAGINA = "pagina"
    PALANCA = "palanca"
    SECCION = "seccion"

@dataclass
class CUVResult:
    """Clase para almacenar el resultado del análisis del CUV"""
    cuv: str
    dispositivo: str
    pagina: str
    palanca: str
    seccion: str
    timestamp: datetime
    is_valid: bool
    error_message: Optional[str] = None

@dataclass
class CUVStructure:
    """Estructura que define las posiciones de cada componente en el CUV"""
    start: int
    end: int
    component: CUVComponent

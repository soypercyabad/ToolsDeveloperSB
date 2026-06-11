from datetime import UTC, datetime
from typing import Optional
from venv import logger
from models.CuvModel import CUVComponent, CUVResult, CUVStructure
from utils.cuvDictionaries import CUVDictionaries


class OrigenPedidoController:
    CUV_LENGTH = 7
    
    def __init__(self):
        self.dictionaries = CUVDictionaries()
        self.cuv_structure = [
            CUVStructure(0, 1, CUVComponent.DISPOSITIVO),
            CUVStructure(1, 3, CUVComponent.PAGINA),
            CUVStructure(3, 5, CUVComponent.PALANCA),
            CUVStructure(5, 7, CUVComponent.SECCION)
        ]

    def _get_component_value(self, cuv: str, structure: CUVStructure) -> tuple[str, str]:
        """Obtiene el valor de un componente del CUV"""
        code = cuv[structure.start:structure.end]
        
        # Manejo especial para páginas
        if structure.component == CUVComponent.PAGINA:
            value = self.dictionaries.get_pagina(code)
            return code, value
            
        # Para otros componentes, usar el diccionario directamente
        dictionary_mapping = {
            CUVComponent.DISPOSITIVO: "dispositivos",
            CUVComponent.PALANCA: "palancas",
            CUVComponent.SECCION: "secciones"
        }
        
        dictionary_name = dictionary_mapping[structure.component]
        dictionary = getattr(self.dictionaries, dictionary_name)
        value = dictionary.get(code, f"{structure.component.value.title()} desconocido")
        return code, value

    def _validate_format(self, cuv: str) -> tuple[bool, Optional[str]]:
        """Valida el formato básico del CUV"""
        if not cuv:
            return False, "CUV no puede estar vacío"
        if len(cuv) != self.CUV_LENGTH:
            return False, f"CUV debe tener {self.CUV_LENGTH} dígitos"
        if not cuv.isdigit():
            return False, "CUV debe contener solo dígitos"
        return True, None

    def validate_cuv(self, cuv: str) -> CUVResult:
        """Valida y analiza un CUV"""
        logger.info(f"Iniciando validación del CUV: {cuv}")
        
        is_valid, error_message = self._validate_format(cuv)
        if not is_valid:
            logger.error(f"Error de validación: {error_message}")
            return CUVResult(
                cuv=cuv,
                dispositivo="",
                pagina="",
                palanca="",
                seccion="",
                timestamp=datetime.now(UTC),
                is_valid=False,
                error_message=error_message
            )

        try:
            components = {}
            for structure in self.cuv_structure:
                code, value = self._get_component_value(cuv, structure)
                components[structure.component.value] = value

            result = CUVResult(
                cuv=cuv,
                dispositivo=components["dispositivo"],
                pagina=components["pagina"],
                palanca=components["palanca"],
                seccion=components["seccion"],
                timestamp=datetime.now(UTC),
                is_valid=True
            )
            
            logger.info(f"CUV {cuv} validado exitosamente")
            return result

        except Exception as e:
            logger.error(f"Error procesando CUV {cuv}: {str(e)}")
            return CUVResult(
                cuv=cuv,
                dispositivo="",
                pagina="",
                palanca="",
                seccion="",
                timestamp=datetime.now(UTC),
                is_valid=False,
                error_message=f"Error interno: {str(e)}"
            )

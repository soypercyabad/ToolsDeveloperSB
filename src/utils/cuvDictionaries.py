from typing import Dict

class CUVDictionaries:
    """Clase para manejar los diccionarios de mapeo del CUV"""

    @property
    def dispositivos(self) -> Dict[str, str]:
        return {
            "1": "Desktop",
            "2": "Mobile",
            "3": "ChatBot",
            "4": "AppConsultora",
            "5": "AppMaquillador",
        }

    def _is_in_range(self, value: str, range_str: str) -> bool:
        """Verifica si un valor está dentro de un rango especificado [start-end]"""
        try:
            # Extraer los números del formato [xx-yy]
            start, end = map(int, range_str.strip("[]").split("-"))
            return start <= int(value) <= end
        except (ValueError, TypeError):
            return False

    def get_pagina(self, code: str) -> str:
        """Método especial para manejar páginas con rangos"""
        paginas_base = {
            "00": "LandingHerramientasVenta",
            "01": "Home",
            "02": "Pedido",
            "03": "LandingLiquidacion",
            "04": "LandingBuscadorTexto",
            "05": "LandingShowroom",
            "06": "LandingGnd",
            "07": "LandingOfertasParaTi",
            "08": "Contenedor",
            "09": "Otras",
            "10": "LandingBuscadorCategoria",
            "11": "LandingGanadoras",
            "12": "Maquillador",
            "13": "ArmaTuPack",
            "14": "LandingDuoPerfecto",
            "15": "LandingPackNuevas",
            "16": "LandingOfertaDelDia",
            "17": "LandingGanaMasCategoria",
            "18": "CaminoBrillante",
            "19": "Ficha",
            "21": "LandingFestival",
            "22": "LandingSubCampania",
            "23": "LandingFavorito",
            "24": "LandingLanzamientos",
            "25": "LandingHvSub",
            "26": "LandingOfertaFinal",
            "27": "LandingGanaMasMarca",
            "28": "LandingTodasLasMarca",
            "29": "LandingCampaniaTematica",
            "30": "BuscadorDesplegable",
            "59": "HomeVenta1",
            "60": "HomeVenta2",
            "61": "DesplegableSugerido",
            "62": "BuscadorSugerido",
            "63": "FichaSugerido",
            "64": "PedidoSugerido",
            "65": "PedidoVenta1",
        }

        # Verificar primero en el diccionario base
        if code in paginas_base:
            return paginas_base[code]

        # Verificar rangos especiales
        ranges = {"[31-50]": "EventoLanding", "[51-57]": "EventoContenedor"}

        for range_str, value in ranges.items():
            if self._is_in_range(code, range_str):
                return value

        return "Página desconocida"

    @property
    def paginas(self) -> Dict[str, str]:
        """
        Este property se mantiene por compatibilidad, pero no se usa directamente
        para la validación de páginas
        """
        return {}

    @property
    def palancas(self) -> Dict[str, str]:
        return {
            "00": "OfertasParaTi",
            "01": "Showroom",
            "02": "Lanzamientos",
            "03": "OfertaDelDia",
            "04": "OfertaFinal",
            "05": "Gnd",
            "06": "Liquidacion",
            "07": "ProductoSugerido",
            "08": "HerramientasVenta",
            "09": "Banners",
            "10": "Digitado",
            "11": "CatalogoLbel",
            "12": "CatalogoEsika",
            "13": "CatalogoCyzone",
            "14": "Ganadoras",
            "15": "ArmaTuPack",
            "16": "DuoPerfecto",
            "17": "PackNuevas",
            "18": "EscogeTuRegalo",
            "19": "OfertasEspeciales",
            "20": "PremioFest",
            "21": "PremioPromo",
            "22": "OfertaDeRevista",
            "23": "Catalogo",
            "26": "OfertaFinalU",
            "27": "OfertaExclusiva",
            "28": "Masivo",
            "29": "Segmentado",
            "30": "Personalizado",
            "31": "CaminoBrillante",
            "33": "CarritoSugerido",
        }

    @property
    def secciones(self) -> Dict[str, str]:
        return {
            "01": "Carrusel",
            "02": "Ficha",
            "03": "Banner",
            "04": "DesplegableBuscador",
            "05": "CarruselVerMas",
            "06": "BannerSuperior",
            "07": "SubCampania",
            "08": "Recomendado",
            "09": "RecomendadoFicha",
            "10": "AppCatalogoPendienteDeAprobar",
            "11": "CatalogoDigitalPendienteDeAprobarCliente",
            "12": "AppMaquilladorPendienteDeAprobarCliente",
            "13": "CatalogoDigitalPendienteDeAprobarProducto",
            "14": "AppMaquilladorPendienteDeAprobarProducto",
            "15": "CarruselUpselling",
            "16": "FichaUpselling",
            "18": "CarruselCrossSelling",
            "19": "FichaCrossSelling",
            "20": "CarruselSugeridos",
            "21": "FichaSugeridos",
            "22": "TiendaOnlinePendienteDeAprobarCliente",
            "23": "TiendaOnlinePendienteDeAprobarProducto",
            "24": "PromocionCondicional",
            "25": "PromocionProducto",
            "26": "Digitado",
            "27": "PopUp",
        }

    @property
    def origenepPedido(self) -> Dict[str, str]:
        return {
            "A": "PEDIDO ESPECIAL",
            "O": "DIGITADO / OCR",
            "OCR": "OCR",
            "W": "WEB",
            "D": "DD",
            "DD": "DD",
            "M": "MIXTO (DD + WEB)",
            "MIXTO": "MIXTO (DD + WEB)",
        }

    @property
    def idPaisIso(self) -> Dict[str, str]:
        return {
            "AR": "1",
            "BOE": "2",
            "CLE": "3",
            "COE": "4",
            "CRL": "5",
            "ECL": "6",
            "SVE": "7",
            "GTE": "8",
            "MXL": "9",
            "PAL": "10",
            "PE": "11",
            "PRL": "12",
            "DOL": "13",
            "VE": "14",
            "BR": "15",
            "US": "16",
        }
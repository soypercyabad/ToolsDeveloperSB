"""
ExcelExporter - Utilidad para exportar datos a archivos Excel.
"""
from pathlib import Path
from datetime import datetime
import csv


class ExcelExporter:
    """Exporta datos a archivos CSV (compatible con Excel sin dependencias adicionales)."""
    
    @staticmethod
    def export_to_csv(data: list[dict], filename: str = None, directory: str = None) -> tuple[bool, str]:
        """
        Exporta una lista de diccionarios a un archivo CSV.
        
        Args:
            data: Lista de diccionarios con los datos a exportar
            filename: Nombre del archivo (opcional, se genera uno por defecto)
            directory: Directorio donde guardar (opcional, usa Descargas por defecto)
            
        Returns:
            Tupla (éxito: bool, mensaje/ruta: str)
        """
        if not data:
            return False, "No hay datos para exportar"
        
        try:
            # Generar nombre de archivo si no se proporciona
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"export_{timestamp}.csv"
            
            # Asegurar extensión .csv
            if not filename.endswith('.csv'):
                filename += '.csv'
            
            # Usar directorio de descargas por defecto
            if not directory:
                directory = Path.home() / "Downloads"
            else:
                directory = Path(directory)
            
            directory.mkdir(parents=True, exist_ok=True)
            filepath = directory / filename
            
            # Obtener headers de las keys del primer diccionario
            headers = list(data[0].keys())
            
            # Escribir CSV
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=headers)
                writer.writeheader()
                writer.writerows(data)
            
            return True, str(filepath)
            
        except Exception as e:
            return False, f"Error al exportar: {str(e)}"
    
    @staticmethod
    def export_rows_to_csv(headers: list[str], rows: list, filename: str = None, directory: str = None) -> tuple[bool, str]:
        """
        Exporta filas con headers a un archivo CSV.
        
        Args:
            headers: Lista de nombres de columnas
            rows: Lista de filas (cada fila puede ser una tupla o lista)
            filename: Nombre del archivo (opcional)
            directory: Directorio donde guardar (opcional)
            
        Returns:
            Tupla (éxito: bool, mensaje/ruta: str)
        """
        if not rows:
            return False, "No hay datos para exportar"
        
        try:
            # Generar nombre de archivo si no se proporciona
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"export_{timestamp}.csv"
            
            # Asegurar extensión .csv
            if not filename.endswith('.csv'):
                filename += '.csv'
            
            # Usar directorio de descargas por defecto
            if not directory:
                directory = Path.home() / "Downloads"
            else:
                directory = Path(directory)
            
            directory.mkdir(parents=True, exist_ok=True)
            filepath = directory / filename
            
            # Escribir CSV
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                for row in rows:
                    writer.writerow(row)
            
            return True, str(filepath)
            
        except Exception as e:
            return False, f"Error al exportar: {str(e)}"

from datetime import datetime
from decimal import Decimal


def format_value(value):
    """Convierte valores a string con el formato correcto para la tabla."""
    if isinstance(value, (Decimal, float)):  # 🔹 Manejar decimales y floats
        return f"{float(value):.2f}"  # 2 decimales en lugar de 4, ajústalo según necesidad
    elif isinstance(value, datetime):  # 🔹 Manejar fechas
        return value.strftime("%d/%m/%Y %H:%M:%S") + f".{value.microsecond // 1000:03d}"
    elif value is None:  # 🔹 Manejar valores nulos
        return "NULL"
    return str(value)
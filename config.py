"""
Módulo: config.py
Descripción: Archivo de configuración global para el sistema de Chat.
Define los parámetros de conexión, límites del sistema y códigos de protocolo.
"""
# Configuración del servidor
HOST = 'localhost'
PORT = 5000

# Protocolo: 'TCP' o 'UDP'
PROTOCOL = 'TCP'

# Número máximo de clientes
MAX_CLIENTS = 5

# Tamaño del buffer
BUFFER_SIZE = 4096

# Diccionario de Tipos de Mensajes
# Estandariza la comunicación entre cliente y servidor para evitar errores de sintaxis.
MSG_TYPES = {
    'REGISTER': 'REG',  # Solicitud de registro
    'REGISTER_OK': 'REG_OK', # Registro exitoso
    'REGISTER_FAIL': 'REG_FAIL', # Registro fallido (duplicado/lleno)
    'BROADCAST': 'BROADCAST', # Mensaje a todos
    'PRIVATE': 'PRIVATE', # Mensaje privado
    'LIST_USERS': 'LIST',# Solicitar lista de usuarios
    'USER_LIST': 'USERS',# Respuesta con lista de usuarios
    'DISCONNECT': 'DISC', # Solicitud de desconexión
    'SERVER_MSG': 'SERVER', # Notificación del sistema
    'ERROR': 'ERROR' # Reporte de error
}
"""
Módulo: protocol.py
Descripción: Capa de abstracción de red.
Implementa el Patrón de Diseño 'Factory' para permitir el cambio dinámico
entre protocolos TCP y UDP sin afectar la lógica de negocio.
Maneja la serialización de mensajes mediante JSON.
"""
import socket
import json
from datetime import datetime
from config import HOST, PORT, PROTOCOL, BUFFER_SIZE

class Message:
    """
    Clase que representa un mensaje en el sistema de chat.
    Encapsula el remitente, contenido y timestamp, y permite
    la serialización a JSON para el transporte por red.
    """
    def __init__(self, msg_type, sender="", content="", recipient=""):
        self.msg_type = msg_type
        self.sender = sender
        self.content = content
        self.recipient = recipient
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def to_json(self):
        """Serializa el objeto mensaje a un string JSON."""
        return json.dumps({
            'type': self.msg_type,
            'sender': self.sender,
            'content': self.content,
            'recipient': self.recipient,
            'timestamp': self.timestamp
        })
    
    @staticmethod
    def from_json(json_str):
        """Deserializa un string JSON y retorna un objeto Message."""
        data = json.loads(json_str)
        msg = Message(data['type'], data['sender'], data['content'], data.get('recipient', ''))
        msg.timestamp = data['timestamp']
        return msg
    
    def format_display(self):
        """Formatea el mensaje para ser mostrado en la interfaz de usuario."""
        return f"[{self.timestamp}] {self.sender}: {self.content}"


class TCPServerSocket:
    """Implementación de socket servidor orientado a conexión (TCP)."""
    def __init__(self, host=HOST, port=PORT):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind((host, port))
        self.socket.listen(5)
        self.protocol = 'TCP'
    
    def accept_client(self):
        """Espera y acepta una nueva conexión entrante."""
        conn, addr = self.socket.accept()
        return TCPClientConnection(conn, addr)
    
    def close(self):
        self.socket.close()


class TCPClientConnection:
    """Wrapper para manejar una conexión individual de cliente TCP."""
    def __init__(self, conn, addr):
        self.conn = conn
        self.addr = addr
    
    def receive(self):
        """Recibe datos del socket y los convierte a objeto Message."""
        data = self.conn.recv(BUFFER_SIZE)
        if data:
            return Message.from_json(data.decode('utf-8'))
        return None
    
    def send(self, message):
        """Envía un objeto Message serializado."""
        self.conn.send(message.to_json().encode('utf-8'))
    
    def close(self):
        self.conn.close()


class TCPClientSocket:
    """Implementación de socket cliente TCP."""
    def __init__(self, host=HOST, port=PORT):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.host = host
        self.port = port
        self.protocol = 'TCP'
    
    def connect(self):
        self.socket.connect((self.host, self.port))
    
    def send(self, message):
        self.socket.send(message.to_json().encode('utf-8'))
    
    def receive(self):
        data = self.socket.recv(BUFFER_SIZE)
        if data:
            return Message.from_json(data.decode('utf-8'))
        return None
    
    def close(self):
        self.socket.close()


class UDPServerSocket:
    """Implementación de socket servidor sin conexión (UDP)."""
    def __init__(self, host=HOST, port=PORT):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind((host, port))
        self.protocol = 'UDP'
        self.clients = {}  # addr -> username
    
    def receive_from(self):
        """Recibe datagramas y retorna (Mensaje, Dirección)."""
        data, addr = self.socket.recvfrom(BUFFER_SIZE)
        if data:
            return Message.from_json(data.decode('utf-8')), addr
        return None, None
    
    def send_to(self, message, addr):
        """Envía datagrama a una dirección específica."""
        self.socket.sendto(message.to_json().encode('utf-8'), addr)
    
    def close(self):
        self.socket.close()


class UDPClientSocket:
    """Implementación de socket cliente UDP."""
    def __init__(self, host=HOST, port=PORT):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind(('', 0))  # Puerto aleatorio
        self.server_addr = (host, port)
        self.protocol = 'UDP'
    
    def connect(self):
        pass  # UDP no requiere conexión
    
    def send(self, message):
        self.socket.sendto(message.to_json().encode('utf-8'), self.server_addr)
    
    def receive(self):
        data, _ = self.socket.recvfrom(BUFFER_SIZE)
        if data:
            return Message.from_json(data.decode('utf-8'))
        return None
    
    def close(self):
        self.socket.close()


def create_server_socket(protocol=None):
    """
    FACTORY METHOD: Crea y retorna un socket servidor del tipo especificado.
    Args:
        protocol (str): 'TCP' o 'UDP'. Si es None, usa el default de config.
    Returns:
        Socket object (TCPServerSocket o UDPServerSocket)
    """
    target_protocol = protocol if protocol else PROTOCOL
    
    if target_protocol == 'TCP':
        return TCPServerSocket()
    return UDPServerSocket()


def create_client_socket(protocol=None):
    """
    FACTORY METHOD: Crea y retorna un socket cliente del tipo especificado.
    Args:
        protocol (str): 'TCP' o 'UDP'.
    """
    target_protocol = protocol if protocol else PROTOCOL
    
    if target_protocol == 'TCP':
        return TCPClientSocket()
    return UDPClientSocket()
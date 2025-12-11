"""
Módulo: client.py
Descripción: Cliente de chat en modo consola (CLI).
Permite la interacción con el servidor mediante comandos de texto.
Soporta selección interactiva de protocolo al inicio.
"""

import threading
import sys
import time
from config import PROTOCOL as DEFAULT_PROTOCOL, MSG_TYPES
from protocol import create_client_socket, Message

class ChatClient:
    """
    Clase que gestiona la lógica del cliente de consola.
    Utiliza dos hilos: uno para recibir inputs del usuario y otro para escuchar al servidor.
    """
    def __init__(self, protocol_mode):
        self.protocol_mode = protocol_mode
        self.client_socket = create_client_socket(self.protocol_mode)
        self.username = None
        self.running = True
        print(f"[CLIENTE] Iniciado en modo {self.protocol_mode}")
    
    def display_help(self):
        """Muestra la lista de comandos disponibles en la consola."""
        print("\n" + "="*50)
        print("COMANDOS DISPONIBLES:")
        print("  /msg <usuario> <mensaje> - Mensaje privado")
        print("  /usuarios                - Ver usuarios conectados")
        print("  /salir                   - Desconectarse")
        print("  /ayuda                   - Mostrar esta ayuda")
        print("  <mensaje>                - Enviar a todos")
        print("="*50 + "\n")
    
    def receive_messages(self):
        """Hilo secundario: Escucha mensajes del servidor y los imprime."""
        while self.running:
            try:
                msg = self.client_socket.receive()
                if not msg:
                    if self.running:
                        print("\n[!] Conexión perdida con el servidor")
                    break
                
                if msg.msg_type == MSG_TYPES['REGISTER_FAIL']:
                    print(f"\n[ERROR] {msg.content}")
                    self.running = False
                    break
                elif msg.msg_type == MSG_TYPES['REGISTER_OK']:
                    print(f"\n[SERVIDOR] {msg.content}")
                    self.display_help()
                elif msg.msg_type == MSG_TYPES['BROADCAST']:
                    print(f"\n{msg.format_display()}")
                elif msg.msg_type == MSG_TYPES['PRIVATE']:
                    if msg.sender == self.username:
                        print(f"\n{msg.content}")
                    else:
                        print(f"\n[PRIVADO] {msg.format_display()}")
                elif msg.msg_type == MSG_TYPES['USER_LIST']:
                    print(f"\n[{msg.timestamp}] {msg.content}")
                elif msg.msg_type == MSG_TYPES['SERVER_MSG']:
                    print(f"\n[SERVIDOR] [{msg.timestamp}] {msg.content}")
                elif msg.msg_type == MSG_TYPES['ERROR']:
                    print(f"\n[ERROR] {msg.content}")
                
                print(f"{self.username}> ", end="", flush=True)
            
            except Exception as e:
                if self.running:
                    print(f"\n[ERROR] {e}")
                break
    
    def send_messages(self):
        """Hilo principal: Lee inputs del usuario y envía comandos/mensajes."""
        try:
            while self.running:
                try:
                    user_input = input(f"{self.username}> ").strip()
                except EOFError:
                    break
                
                if not user_input:
                    continue
                
                if user_input.startswith("/salir"):
                    msg = Message(MSG_TYPES['DISCONNECT'], self.username)
                    self.client_socket.send(msg)
                    print("[!] Desconectando...")
                    break
                
                elif user_input.startswith("/usuarios"):
                    msg = Message(MSG_TYPES['LIST_USERS'], self.username)
                    self.client_socket.send(msg)
                
                elif user_input.startswith("/msg "):
                    parts = user_input[5:].split(" ", 1)
                    if len(parts) < 2:
                        print("[!] Uso: /msg <usuario> <mensaje>")
                        continue
                    recipient, content = parts
                    msg = Message(MSG_TYPES['PRIVATE'], self.username, content, recipient)
                    self.client_socket.send(msg)
                
                elif user_input.startswith("/ayuda"):
                    self.display_help()
                
                elif user_input.startswith("/"):
                    print("[!] Comando no reconocido. Use /ayuda")
                
                else:
                    msg = Message(MSG_TYPES['BROADCAST'], self.username, user_input)
                    self.client_socket.send(msg)
        
        except Exception as e:
            print(f"[ERROR] {e}")
        finally:
            self.running = False
    
    def connect(self):
        """Inicia el proceso de conexión y registro en el servidor."""
        try:
            self.client_socket.connect()
            
            while True:
                self.username = input("Ingrese su nombre de usuario: ").strip()
                if self.username and len(self.username) <= 20:
                    if " " not in self.username:
                        break
                print("[!] Nombre inválido (sin espacios, máx 20 caracteres)")
            
            msg = Message(MSG_TYPES['REGISTER'], self.username)
            self.client_socket.send(msg)
            
            recv_thread = threading.Thread(target=self.receive_messages)
            recv_thread.daemon = True
            recv_thread.start()
            
            time.sleep(0.5)
            
            if self.running:
                self.send_messages()
        
        except ConnectionRefusedError:
            print("[ERROR] No se pudo conectar al servidor")
        except KeyboardInterrupt:
            print("\n[!] Interrumpido por el usuario")
        except Exception as e:
             print(f"[ERROR CRÍTICO] {e}")
        finally:
            self.running = False
            self.client_socket.close()
            print("[!] Conexión cerrada")

if __name__ == "__main__":
    print("--- CHAT CLIENTE DE CONSOLA ---")
    
    # 1. Si pasas argumento al ejecutar, lo usa (ej: python client.py UDP)
    if len(sys.argv) > 1:
        selected_protocol = sys.argv[1].upper()
    else:
        # 2. Si no, TE PREGUNTA qué quieres usar
        while True:
            choice = input("¿Qué protocolo usar? (TCP/UDP) [Enter para Default]: ").strip().upper()
            if choice in ['TCP', 'UDP']:
                selected_protocol = choice
                break
            elif choice == "":
                selected_protocol = DEFAULT_PROTOCOL
                break
            print("Por favor escriba TCP o UDP.")

    try:
        client = ChatClient(selected_protocol)
        client.connect()
    except Exception as e:
        print(f"Error al iniciar: {e}")
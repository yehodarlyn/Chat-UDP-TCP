"""
Módulo: menu.py
Descripción: Interfaz Gráfica (GUI) para el cliente de chat.
Desarrollada con Tkinter. Permite al usuario interactuar visualmente
con el sistema, controlar el estado del servidor (Iniciar/Apagar/Cambiar Protocolo)
y ver logs en tiempo real.
"""
import tkinter as tk
from tkinter import simpledialog, messagebox
import subprocess
import threading
import sys
from datetime import datetime  
from config import PROTOCOL as DEFAULT_PROTOCOL, MSG_TYPES
from protocol import create_client_socket, Message

# --- Variables Globales ---
server_process = None
server_thread = None
is_server_running = False

# --- Colores del Tema ---
COLOR_FONDO = "#121212"
COLOR_CAJAS = "#1e1e1e"
COLOR_TEXTO = "#ffffff"
COLOR_TITULO = "#ffffff"
COLOR_VERDE = "#27ae60"
COLOR_ROJO = "#c0392b"
COLOR_AZUL = "#2980b9"
COLOR_SECUNDARIO = "#34495e"

# --- Clase Cliente Chat GUI ---
class GuiChatClient:
    def __init__(self, master_frame, get_protocol_callback):
        self.client_socket = None
        self.username = None
        self.running = False
        self.get_protocol_callback = get_protocol_callback
        
        # Elementos de la interfaz de usuario
        self.frame = tk.Frame(master_frame, bg=COLOR_FONDO)
        
        # Despliegue de chat
        self.chat_area = tk.Text(self.frame, bg="white", fg="black", font=("Arial", 10), state=tk.DISABLED, highlightbackground="black", highlightthickness=2)
        self.scrollbar = tk.Scrollbar(self.frame, command=self.chat_area.yview)
        self.chat_area.configure(yscrollcommand=self.scrollbar.set)
        
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_area.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Area para input de mensajes
        self.input_frame = tk.Frame(self.frame, bg=COLOR_FONDO)
        self.input_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=15, pady=(0, 15))
        
        self.msg_entry = tk.Entry(self.input_frame, font=("Arial", 12), bg="white", fg="black", highlightbackground="black", highlightthickness=2, relief="flat")
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=5)
        self.msg_entry.bind("<Return>", lambda e: self.send_message())
        
        self.send_btn = tk.Button(self.input_frame, text="Enviar", command=self.send_message, bg=COLOR_AZUL, fg="white", font=("Arial", 10, "bold"), relief="flat")
        self.send_btn.pack(side=tk.RIGHT)
        
        self.connect_btn = tk.Button(self.frame, text="Conectar al Chat", command=self.connect, bg=COLOR_VERDE, fg="white", font=("Arial", 12, "bold"))
        self.connect_btn.place(relx=0.5, rely=0.5, anchor="center") 

    def get_time(self):
        """Helper para obtener la hora actual formateada"""
        return datetime.now().strftime("%H:%M:%S")

    def log(self, msg):
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(tk.END, msg + "\n")
        self.chat_area.see(tk.END)
        self.chat_area.config(state=tk.DISABLED)

    def connect(self):
        if not is_server_running:
            messagebox.showerror("Error", "El servidor no está iniciado.")
            return

        username = simpledialog.askstring("Login", "Ingrese su nombre de usuario:")
        if not username:
            return
            
        try:
            selected_protocol = self.get_protocol_callback()
            
            # Limpiar el chat al conectar para no confundir mensajes viejos
            self.chat_area.config(state=tk.NORMAL)
            self.chat_area.delete('1.0', tk.END)
            self.chat_area.config(state=tk.DISABLED)
            
            self.client_socket = create_client_socket(selected_protocol)
            self.client_socket.connect()
            self.username = username
            
            # Registro en el servidor
            msg = Message(MSG_TYPES['REGISTER'], self.username)
            self.client_socket.send(msg)
            
            self.running = True
            self.connect_btn.place_forget()
            
            threading.Thread(target=self.receive_messages, daemon=True).start()
            # Log local con hora
            self.log(f"[{self.get_time()}] --- Conectado usando {selected_protocol} ---")
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo conectar: {e}")

    def receive_messages(self):
        while self.running:
            try:
                msg = self.client_socket.receive()
                if not msg:
                    break
                
                display_text = ""
                # AQUI AGREGAMOS LA HORA A LOS MENSAJES DEL SISTEMA
                time_str = self.get_time()
                
                if msg.msg_type == MSG_TYPES['REGISTER_OK']:
                    display_text = f"[{time_str}] [SISTEMA] {msg.content}"
                elif msg.msg_type == MSG_TYPES['BROADCAST']:
                    # Este ya trae fecha desde el servidor (protocol.py)
                    display_text = msg.format_display()
                elif msg.msg_type == MSG_TYPES['PRIVATE']:
                    display_text = f"[{time_str}] [PRIVADO] {msg.sender}: {msg.content}"
                elif msg.msg_type == MSG_TYPES['SERVER_MSG']:
                    display_text = f"[{time_str}] [SERVIDOR] {msg.content}"
                elif msg.msg_type == MSG_TYPES['ERROR']:
                    display_text = f"[{time_str}] [ERROR] {msg.content}"
                
                if display_text:
                    ventana.after(0, self.log, display_text)
                    
            except Exception as e:
                ventana.after(0, self.log, f"[{self.get_time()}] [ERROR DE CONEXIÓN] {e}")
                break
        
        self.running = False
        ventana.after(0, self.reset_ui)

    def send_message(self):
        if not self.running: return
        
        content = self.msg_entry.get().strip()
        if not content: return
        
        try:
            if content.startswith("/msg "):
                parts = content[5:].split(" ", 1)
                if len(parts) == 2:
                    recipient, text = parts
                    msg = Message(MSG_TYPES['PRIVATE'], self.username, text, recipient)
                    self.client_socket.send(msg)
                    # Log local con hora
                    self.log(f"[{self.get_time()}] [YO -> {recipient}] {text}")
            else:
                msg = Message(MSG_TYPES['BROADCAST'], self.username, content)
                self.client_socket.send(msg)
                # Log local con hora
                self.log(f"[{self.get_time()}] [YO] {content}")
            
            self.msg_entry.delete(0, tk.END)
        except Exception as e:
            self.log(f"[{self.get_time()}] [ERROR AL ENVIAR] {e}")

    def reset_ui(self):
        self.connect_btn.place(relx=0.5, rely=0.5, anchor="center")
        self.log(f"[{self.get_time()}] [DESCONECTADO]")

# --- Funciones Principales ---

def log_server(message):
    """Función para escribir en la caja negra (Server Logs) con hora"""
    def _update():
        # Obtenemos hora actual
        timestamp = datetime.now().strftime("%H:%M:%S")
        # Insertamos con formato [HORA] Mensaje
        server_log_area.insert(tk.END, f"[{timestamp}] {message}\n")
        server_log_area.see(tk.END)
    ventana.after(0, _update)

def run_server_process():
    global server_process, is_server_running
    
    selected_protocol = protocol_var.get()
    
    try:
        # Usamos stderr=subprocess.STDOUT para ver errores reales en el log
        server_process = subprocess.Popen(
            [sys.executable, "-u", "server.py", selected_protocol],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, 
            text=True,
            bufsize=1,
            cwd="."
        )
        is_server_running = True
        log_server(f">>> INICIANDO SERVIDOR EN MODO {selected_protocol}...")
        
        radio_tcp.config(state=tk.DISABLED)
        radio_udp.config(state=tk.DISABLED)
        
        for line in iter(server_process.stdout.readline, ''):
            if line: log_server(line.strip())
            
        is_server_running = False
        log_server(">>> SERVIDOR DETENIDO")
        ventana.after(0, update_server_btn_state)
        
    except Exception as e:
        log_server(f"!!! Error crítico al iniciar: {e}")
        is_server_running = False
        ventana.after(0, update_server_btn_state)

def toggle_server():
    global server_process, is_server_running
    
    if is_server_running:
        # Apagar
        if server_process:
            server_process.terminate()
            server_process = None
        is_server_running = False
        boton_server.config(text="Iniciar Servidor", bg=COLOR_TITULO, fg="black")
        
        radio_tcp.config(state=tk.NORMAL)
        radio_udp.config(state=tk.NORMAL)
    else:
        # Prender
        threading.Thread(target=run_server_process, daemon=True).start()
        boton_server.config(text="Apagar Servidor", bg=COLOR_TITULO, fg="black")

def update_server_btn_state():
    if is_server_running:
        boton_server.config(text="Apagar Servidor", bg=COLOR_TITULO, fg="black")
    else:
        boton_server.config(text="Iniciar Servidor", bg=COLOR_TITULO, fg="black")
        radio_tcp.config(state=tk.NORMAL)
        radio_udp.config(state=tk.NORMAL)

def show_server_logs():
    chat_client.frame.pack_forget()
    server_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

def show_chat():
    server_frame.pack_forget()
    chat_client.frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

# --- Interfaz Gráfica ---
ventana = tk.Tk()
ventana.title("Chat de UDP/TCP - Proyecto Redes")
ventana.geometry("700x650")
ventana.configure(bg=COLOR_FONDO)

# Header
titulo = tk.Label(ventana, text="Chat Redes", font=("Arial", 22, "bold"), bg=COLOR_FONDO, fg=COLOR_TITULO)
titulo.pack(pady=10)

# --- SELECCION DE PROTOCOLO ---
frame_protocolo = tk.Frame(ventana, bg=COLOR_FONDO)
frame_protocolo.pack(pady=5)

lbl_proto = tk.Label(frame_protocolo, text="Protocolo:", bg=COLOR_FONDO, fg="#bdc3c7", font=("Arial", 10))
lbl_proto.pack(side=tk.LEFT, padx=5)

protocol_var = tk.StringVar(value="TCP")

radio_tcp = tk.Radiobutton(frame_protocolo, text="TCP", variable=protocol_var, value="TCP", 
                           bg=COLOR_FONDO, fg="white", selectcolor="#34495e", font=("Arial", 10, "bold"))
radio_tcp.pack(side=tk.LEFT, padx=10)

radio_udp = tk.Radiobutton(frame_protocolo, text="UDP", variable=protocol_var, value="UDP", 
                           bg=COLOR_FONDO, fg="white", selectcolor="#34495e", font=("Arial", 10, "bold"))
radio_udp.pack(side=tk.LEFT, padx=10)

# Botones Superiores
frame_controles = tk.Frame(ventana, bg=COLOR_FONDO)
frame_controles.pack(side=tk.BOTTOM, pady=20)

boton_server = tk.Button(frame_controles, text="Iniciar Servidor", bg=COLOR_TITULO, fg="black", font=("Arial", 12, "bold"), width=15, command=toggle_server)
boton_server.grid(row=0, column=0, padx=10)

boton_chat = tk.Button(frame_controles, text="Chatear", bg=COLOR_TITULO, fg="black", font=("Arial", 12, "bold"), width=15, command=show_chat)
boton_chat.grid(row=0, column=1, padx=10)

boton_logs = tk.Button(frame_controles, text="Ver Logs", bg=COLOR_TITULO, fg="black", font=("Arial", 12, "bold"), width=15, command=show_server_logs)
boton_logs.grid(row=0, column=2, padx=10)

# --- Vistas ---

# 1. Vista de registros en el servidor (Caja Negra)
server_frame = tk.Frame(ventana, bg=COLOR_FONDO)
server_log_area = tk.Text(server_frame, bg=COLOR_TITULO, fg="#000000", font=("Consolas", 10), highlightbackground="#333", highlightthickness=2) # Puse letras verdes estilo hacker
server_scroll = tk.Scrollbar(server_frame, command=server_log_area.yview)
server_log_area.configure(yscrollcommand=server_scroll.set)

server_scroll.pack(side=tk.RIGHT, fill=tk.Y)
server_log_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=15)

# 2. Vista del chat (Instancia)
chat_client = GuiChatClient(ventana, lambda: protocol_var.get())

# Iniciar mostrando logs
show_server_logs()

ventana.mainloop()
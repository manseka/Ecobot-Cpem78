import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import serial
import serial.tools.list_ports
import threading
import time
import json
import os

class RobotArmGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Control de Brazo Robótico - ECOBOT - CPEM 78 - msk")
        self.root.geometry("750x700")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.ser = None
        self.connected = False
        self.has_recorded_moves = False
        self.serial_lock = threading.Lock()
        
        self.debounce_timers = [None] * 6
        self.CONFIG_FILE = "config.json"

        # Frame de Conexión
        connection_frame = ttk.LabelFrame(root, text="Conexión", padding="10")
        connection_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(connection_frame, text="Puerto COM:").pack(side="left", padx=5)
        
        self.port_combobox = ttk.Combobox(connection_frame, values=self.get_serial_ports(), width=15)
        self.port_combobox.pack(side="left", padx=5)
        if self.port_combobox['values']:
            self.port_combobox.current(0)

        self.connect_button = ttk.Button(connection_frame, text="Conectar", command=self.toggle_connection)
        self.connect_button.pack(side="left", padx=5)
        
        self.refresh_button = ttk.Button(connection_frame, text="Refrescar", command=self.refresh_ports)
        self.refresh_button.pack(side="left", padx=5)

        # Test button
        self.test_button = ttk.Button(connection_frame, text="Probar", command=self.test_connection)
        self.test_button.pack(side="left", padx=5)

        # Controles
        controls_frame = ttk.LabelFrame(root, text="Controles Manuales", padding="10")
        controls_frame.pack(fill="x", padx=10, pady=5)

        self.servo_sliders = []
        self.min_entries = []
        self.max_entries = []
        
        servo_names = ["Base", "Hombro", "Codo", "Muñeca", "Rotacion", "Pinza"]
        
        for i, name in enumerate(servo_names):
            frame = ttk.Frame(controls_frame)
            frame.pack(fill="x", pady=2)
            
            ttk.Label(frame, text=f"{name}:", width=10).pack(side="left")

            ttk.Label(frame, text="Min:").pack(side="left", padx=(10,2))
            min_entry = ttk.Entry(frame, width=4)
            min_entry.insert(0, "0")
            min_entry.pack(side="left")
            self.min_entries.append(min_entry)

            slider = ttk.Scale(frame, from_=0, to=180, orient="horizontal",
                              command=lambda val, idx=i: self.on_slider_change(idx, val))
            slider.set(90)
            slider.pack(side="left", fill="x", expand=True, padx=10)
            self.servo_sliders.append(slider)

            ttk.Label(frame, text="Max:").pack(side="left", padx=(10,2))
            max_entry = ttk.Entry(frame, width=4)
            max_entry.insert(0, "180")
            max_entry.pack(side="left")
            self.max_entries.append(max_entry)

        # Configuración
        config_frame = ttk.Frame(controls_frame)
        config_frame.pack(pady=10)
        
        ttk.Label(config_frame, text="Velocidad:").pack(side="left", padx=(0,5))
        self.speed_entry = ttk.Entry(config_frame, width=6)
        self.speed_entry.insert(0, "15")
        self.speed_entry.pack(side="left")

        self.apply_btn = ttk.Button(config_frame, text="Aplicar Config", command=self.apply_settings)
        self.apply_btn.pack(side="left", padx=20)

        # Automatización
        auto_frame = ttk.LabelFrame(root, text="Automatización", padding="10")
        auto_frame.pack(fill="x", padx=10, pady=5)

        btn_frame = ttk.Frame(auto_frame)
        btn_frame.pack(fill="x")

        buttons = [
            ("Grabar", 'R'),
            ("Reproducir", 'E'),
            ("Detener", 'S'),
            ("Limpiar", 'C')
        ]
        
        for text, cmd in buttons:
            ttk.Button(btn_frame, text=text, 
                      command=lambda c=cmd: self.send_command(c)).pack(side="left", padx=5, pady=5)

        # Estado
        status_frame = ttk.LabelFrame(root, text="Estado", padding="10")
        status_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.status_text = tk.Text(status_frame, height=8, state="disabled", wrap="word")
        self.status_text.pack(fill="both", expand=True)
        
        self.load_config()
        self.update_ui_state()

    def _write_to_serial(self, command_str):
        if self.connected and self.ser and self.ser.is_open:
            try:
                # Asegurar que el comando termina con newline o un salto de linea, 
                # porque si nno tira a colgarse con algunos comandos
                if not command_str.endswith('\n'):
                    command_str += '\n'
                
                # Enviar comando
                with self.serial_lock:
                    self.ser.write(command_str.encode('ascii'))
                    self.ser.flush()  # Forzar envío inmediato
                
                self.log_status(f"Enviado: {command_str.strip()}")
                
            except serial.SerialException:
                self.log_status("Error: Puerto serial desconectado")
                self.toggle_connection()
            except Exception as e:
                self.log_status(f"Error enviando comando: {e}")
        else:
            self.log_status("Error: No conectado al Arduino")

    def on_slider_change(self, servo_index, value):
        if self.debounce_timers[servo_index]:
            self.root.after_cancel(self.debounce_timers[servo_index])
        
        self.debounce_timers[servo_index] = self.root.after(
            200, lambda idx=servo_index, val=value: self.send_servo_command(idx, val)
        )

    def send_servo_command(self, servo_index, value):
        try:
            angle = int(float(value))
            min_val = int(self.min_entries[servo_index].get())
            max_val = int(self.max_entries[servo_index].get())
            
            angle = max(min(angle, max_val), min_val)
            self._write_to_serial(f"M,{servo_index},{angle}")
        except ValueError:
            pass


# envia comandos
    def send_command(self, command_char):
        self._write_to_serial(command_char)
        if command_char == 'R': 
            self.has_recorded_moves = True
        elif command_char == 'C':
            self.has_recorded_moves = False
        self.update_ui_state()

    def apply_settings(self):
        if not self.connected:
            messagebox.showerror("Error", "Conecte primero al Arduino")
            return
        
        try:
            speed = int(self.speed_entry.get())
            if speed <= 0:
                raise ValueError("Velocidad debe ser > 0")
            
            self._write_to_serial(f"V,{speed}")
            
            for i in range(6):
                min_val = int(self.min_entries[i].get())
                max_val = int(self.max_entries[i].get())
                
                if min_val >= max_val or min_val < 0 or max_val > 180:
                    raise ValueError(f"Límites inválidos servo {i}")
                
                self.servo_sliders[i].config(from_=min_val, to=max_val)
                self._write_to_serial(f"L,{i},{min_val},{max_val}")
                time.sleep(0.1)
                
            self.log_status("Configuración aplicada")
            
        except ValueError as e:
            messagebox.showerror("Error", str(e))

    def get_serial_ports(self):
        return [port.device for port in serial.tools.list_ports.comports()]
    
    def refresh_ports(self):
        ports = self.get_serial_ports()
        self.port_combobox['values'] = ports
        if ports:
            self.port_combobox.current(0)

    def toggle_connection(self):
        if not self.connected:
            try:
                port = self.port_combobox.get()
                if not port:
                    self.log_status("Seleccione un puerto")
                    return
                
                self.ser = serial.Serial(port, 9600, timeout=1)
                time.sleep(2)  # Esperar a que Arduino se reinicie
                
                # Limpiar buffer de entrada
                self.ser.reset_input_buffer()
                
                # Enviar un comando de prueba
                self.ser.write(b'\n')
                self.ser.flush()
                
                # Esperar respuesta del Arduino
                start_time = time.time()
                while time.time() - start_time < 5:  # Esperar máximo 5 segundos
                    if self.ser.in_waiting > 0:
                        line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                        self.log_status(f"Recibido: {line}")
                        
                        if "READY" in line:
                            self.connected = True
                            self.connect_button.config(text="Desconectar")
                            self.log_status(f"Conectado exitosamente a {port}")
                            
                            # Iniciar thread de lectura
                            self.read_thread = threading.Thread(target=self.read_serial, daemon=True)
                            self.read_thread.start()
                            
                            # Habilitar controles
                            self.update_ui_state()
                            return
                    
                    time.sleep(0.1)
                
                # Si no se recibió READY, intentar conexión directa
                self.log_status("Intentando conexión directa...")
                self.connected = True
                self.connect_button.config(text="Desconectar")
                self.log_status(f"Conectado a {port} (modo directo)")
                
                # Iniciar thread de lectura
                self.read_thread = threading.Thread(target=self.read_serial, daemon=True)
                self.read_thread.start()
                
                # Habilitar controles
                self.update_ui_state()
                
            except Exception as e:
                self.log_status(f"Error de conexión: {e}")
                if self.ser and self.ser.is_open:
                    self.ser.close()
                self.ser = None
        else:
            # Desconectar
            if self.ser and self.ser.is_open:
                self.ser.close()
            self.connected = False
            self.connect_button.config(text="Conectar")
            self.log_status("Desconectado")
            self.update_ui_state()

    def read_serial(self):
        """Hilo para leer datos del Arduino continuamente"""
        while self.connected and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting > 0:
                    with self.serial_lock:
                        line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        self.root.after(0, self.log_status, f"Arduino: {line}")
                else:
                    time.sleep(0.1)
            except serial.SerialException:
                self.root.after(0, self.toggle_connection)
                break
            except Exception as e:
                self.root.after(0, self.log_status, f"Error lectura: {e}")
                time.sleep(0.1)

    def test_connection(self):
        """Probar la conexión enviando un comando simple"""
        if self.connected and self.ser:
            try:
                self._write_to_serial("M,0,90")  # Mover servo 0 a 90°
                time.sleep(1)
                return True
            except:
                pass
        return False

    def log_status(self, message):
        self.status_text.config(state="normal")
        self.status_text.insert(tk.END, message + "\n")
        self.status_text.see(tk.END)
        self.status_text.config(state="disabled")

    def update_ui_state(self):
        """Habilitar/deshabilitar controles según estado de conexión"""
        state = "normal" if self.connected else "disabled"
        
        # Habilitar/deshabilitar todos los controles
        for slider in self.servo_sliders:
            slider.config(state=state)
        
        for entry in self.min_entries + self.max_entries:
            entry.config(state=state)
        
        self.speed_entry.config(state=state)
        self.apply_btn.config(state=state)
        
        self.log_status("Controles " + ("habilitados" if self.connected else "deshabilitados"))

    def load_config(self):
        if os.path.exists(self.CONFIG_FILE):
            try:
                with open(self.CONFIG_FILE, 'r') as f:
                    config = json.load(f)
                
                self.speed_entry.delete(0, tk.END)
                self.speed_entry.insert(0, config.get("speed", "15"))
                
                for i, servo in enumerate(config.get("servos", [])):
                    if i < 6:
                        self.min_entries[i].delete(0, tk.END)
                        self.min_entries[i].insert(0, servo.get("min", "0"))
                        self.max_entries[i].delete(0, tk.END)
                        self.max_entries[i].insert(0, servo.get("max", "180"))
                        self.servo_sliders[i].set(float(servo.get("position", 90)))
                        
            except:
                pass

    def save_config(self):
        config = {
            "speed": self.speed_entry.get(),
            "servos": []
        }
        
        for i in range(6):
            config["servos"].append({
                "min": self.min_entries[i].get(),
                "max": self.max_entries[i].get(),
                "position": self.servo_sliders[i].get()
            })
        
        try:
            with open(self.CONFIG_FILE, 'w') as f:
                json.dump(config, f, indent=2)
        except:
            pass

    def on_closing(self):
        self.save_config()
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = RobotArmGUI(root)
    root.mainloop()
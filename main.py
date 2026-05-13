import customtkinter as ctk

import serial

import serial.tools.list_ports

import time

import threading

from PIL import Image

import os

import math



import matplotlib.pyplot as plt

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg



# --- GUI Settings ---

ctk.set_appearance_mode("Dark")

ctk.set_default_color_theme("blue")



class WindingMachineGUI(ctk.CTk):

    def __init__(self):

        super().__init__()



        self.title("Filament Winding Control - Pro Dashboard")

        self.geometry("1200x850")

       

        # Variables for connection, printing, and data

        self.serial_conn = None

        self.gcode_lines = []

        self.is_printing = False

        self.is_paused = False      

        self.current_line_index = 0

        self.ok_received = False

       

        # Keep track of time for anti-lag

        self.last_jog_time = 0

       

        # Graph variables

        self.plot_data_y = [0] * 100

        self.plot_data_x = list(range(100))



        # --- GRID LAYOUT ---

        self.grid_columnconfigure(1, weight=1)

        self.grid_rowconfigure(0, weight=1)



        # --- LEFT SIDEBAR (Connection & Status) ---

        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)

        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")

        self.sidebar_frame.grid_rowconfigure(4, weight=1)



        # --- RIGHT MAIN AREA (Controls, File, Terminal & Plot) ---

        self.main_frame = ctk.CTkFrame(self)

        self.main_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

       

        self.main_frame.grid_rowconfigure(3, weight=1)

        self.main_frame.grid_columnconfigure(0, weight=1)

        self.main_frame.grid_columnconfigure(1, weight=3)



        # --- LOGO ---

        try:

            logo_image = ctk.CTkImage(light_image=Image.open("logo.jpg"),

                                      dark_image=Image.open("logo.jpg"),

                                      size=(360, 160))

           

            self.logo_header_frame = ctk.CTkFrame(self.main_frame, fg_color="#2b2b2b")

            self.logo_header_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

            self.logo_header_frame.grid_rowconfigure(0, weight=1)

            self.logo_header_frame.grid_columnconfigure(0, weight=1)



            self.logo_label = ctk.CTkLabel(self.logo_header_frame, image=logo_image, text="", anchor="center")

            self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="nsew")

        except Exception as e:

            self.logo_header_frame = ctk.CTkFrame(self.main_frame, fg_color="#2b2b2b")

            self.logo_header_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

            self.logo_header_frame.grid_rowconfigure(0, weight=1)

            self.logo_header_frame.grid_columnconfigure(0, weight=1)



            self.logo_label = ctk.CTkLabel(self.logo_header_frame, text="FJ WINDING", font=ctk.CTkFont(size=24, weight="bold"))

            self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))



        # --- Sidebar Controls ---

        self.port_var = ctk.StringVar(value="Select Port")

        self.port_dropdown = ctk.CTkOptionMenu(self.sidebar_frame, variable=self.port_var, values=self.get_com_ports())

        self.port_dropdown.grid(row=0, column=0, padx=20, pady=10)



        self.baud_var = ctk.StringVar(value="115200")

        baudrates = ["9600", "38400", "57600", "115200", "250000"]

        self.baud_dropdown = ctk.CTkOptionMenu(self.sidebar_frame, variable=self.baud_var, values=baudrates)

        self.baud_dropdown.grid(row=1, column=0, padx=20, pady=10)



        self.refresh_btn = ctk.CTkButton(self.sidebar_frame, text="Refresh Ports", command=self.refresh_ports)

        self.refresh_btn.grid(row=2, column=0, padx=20, pady=10)



        self.connect_btn = ctk.CTkButton(self.sidebar_frame, text="Connect", command=self.toggle_connection, fg_color="green")

        self.connect_btn.grid(row=3, column=0, padx=20, pady=10)



        # -- 1. Manual Control (Jogging) --

        self.jog_frame = ctk.CTkFrame(self.main_frame)

        self.jog_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

       

        ctk.CTkLabel(self.jog_frame, text="Manual Control", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, columnspan=5, pady=5)



        # Z-axis removed from here!

        axis_config = [

            {"name": "X", "letter": "X", "steps": [100, 10], "tool": None, "speed": 3000},

            {"name": "Y", "letter": "Y", "steps": [100, 10], "tool": None, "speed": 2000},

            {"name": "Mandrel", "letter": "E", "steps": [360, 90], "tool": "T0", "speed": 7000},

            {"name": "Eye", "letter": "E", "steps": [200, 20], "tool": "T1", "speed": 12000}

        ]



        for i, config in enumerate(axis_config):

            ctk.CTkLabel(self.jog_frame, text=config["name"]).grid(row=i+1, column=0, padx=10, pady=2, sticky="w")

           

            step_big = config["steps"][0]

            step_small = config["steps"][1]

            snelheid = config["speed"]

           

            ctk.CTkButton(self.jog_frame, text=f"-{step_big}", width=40,

                          command=lambda a=config["letter"], d=-step_big, t=config["tool"], s=snelheid: self.jog_axis(a, d, t, s)).grid(row=i+1, column=1, padx=2, pady=2)

           

            ctk.CTkButton(self.jog_frame, text=f"-{step_small}", width=40,

                          command=lambda a=config["letter"], d=-step_small, t=config["tool"], s=snelheid: self.jog_axis(a, d, t, s)).grid(row=i+1, column=2, padx=2, pady=2)

           

            ctk.CTkButton(self.jog_frame, text=f"+{step_small}", width=40,

                          command=lambda a=config["letter"], d=step_small, t=config["tool"], s=snelheid: self.jog_axis(a, d, t, s)).grid(row=i+1, column=3, padx=2, pady=2)

           

            ctk.CTkButton(self.jog_frame, text=f"+{step_big}", width=40,

                          command=lambda a=config["letter"], d=step_big, t=config["tool"], s=snelheid: self.jog_axis(a, d, t, s)).grid(row=i+1, column=4, padx=2, pady=2)



        self.zero_btn = ctk.CTkButton(self.jog_frame, text="Zero X, Y", width=80, command=lambda: self.send_gcode("G92 X0 Y0"))

        self.zero_btn.grid(row=1, column=5, rowspan=2, padx=20, pady=5)



        # -- 2. PARAMETERS & GENERATION --

        self.settings_frame = ctk.CTkFrame(self.main_frame)

        self.settings_frame.grid(row=1, column=0, columnspan=2, padx=10, pady=5, sticky="nsew")



        ctk.CTkLabel(self.settings_frame, text="Winding Parameters", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, columnspan=8, pady=2)



        # GUI Variables

        self.var_x_homing = ctk.StringVar(value="20")

        self.var_y_homing = ctk.StringVar(value="75")

        self.var_offset = ctk.StringVar(value="37")

        self.var_offset_y = ctk.StringVar(value="0")

        self.var_radius_bol = ctk.StringVar(value="60.0")

        self.var_factor = ctk.StringVar(value="0.95")

        self.var_lengte_recht = ctk.StringVar(value="140.0")



        # Layout Row 1

        ctk.CTkLabel(self.settings_frame, text="X Homing:").grid(row=1, column=0, padx=5, pady=2, sticky="e")

        ctk.CTkEntry(self.settings_frame, textvariable=self.var_x_homing, width=70).grid(row=1, column=1, padx=5, pady=2, sticky="w")



        ctk.CTkLabel(self.settings_frame, text="Y Homing:").grid(row=1, column=2, padx=5, pady=2, sticky="e")

        ctk.CTkEntry(self.settings_frame, textvariable=self.var_y_homing, width=70).grid(row=1, column=3, padx=5, pady=2, sticky="w")



        ctk.CTkLabel(self.settings_frame, text="Offset (X):").grid(row=1, column=4, padx=5, pady=2, sticky="e")

        ctk.CTkEntry(self.settings_frame, textvariable=self.var_offset, width=70).grid(row=1, column=5, padx=5, pady=2, sticky="w")



        ctk.CTkLabel(self.settings_frame, text="Offset (Y):").grid(row=1, column=6, padx=5, pady=2, sticky="e")

        ctk.CTkEntry(self.settings_frame, textvariable=self.var_offset_y, width=70).grid(row=1, column=7, padx=5, pady=2, sticky="w")



        # Layout Row 2

        ctk.CTkLabel(self.settings_frame, text="Dome Radius:").grid(row=2, column=0, padx=5, pady=2, sticky="e")

        ctk.CTkEntry(self.settings_frame, textvariable=self.var_radius_bol, width=70).grid(row=2, column=1, padx=5, pady=2, sticky="w")



        ctk.CTkLabel(self.settings_frame, text="Shift Factor:").grid(row=2, column=2, padx=5, pady=2, sticky="e")

        ctk.CTkEntry(self.settings_frame, textvariable=self.var_factor, width=70).grid(row=2, column=3, padx=5, pady=2, sticky="w")



        ctk.CTkLabel(self.settings_frame, text="Straight Length:").grid(row=2, column=4, padx=5, pady=2, sticky="e")

        ctk.CTkEntry(self.settings_frame, textvariable=self.var_lengte_recht, width=70).grid(row=2, column=5, padx=5, pady=2, sticky="w")



        # Generate Button

        self.generate_btn = ctk.CTkButton(self.settings_frame, text="Generate & Load", command=self.generate_and_load_gcode, fg_color="#1f538d", hover_color="#14375e")

        self.generate_btn.grid(row=1, column=8, rowspan=2, padx=20, pady=5, sticky="ns")



        # -- 3. G-Code Print Controls --

        self.file_frame = ctk.CTkFrame(self.main_frame)

        self.file_frame.grid(row=2, column=0, columnspan=2, padx=10, pady=5, sticky="nsew")

        for i in range(5):

            self.file_frame.grid_columnconfigure(i, weight=1)



        self.file_label = ctk.CTkLabel(self.file_frame, text="Adjust parameters and click 'Generate & Load'", fg_color="gray30", corner_radius=5)

        self.file_label.grid(row=0, column=0, columnspan=5, padx=10, pady=10, sticky="ew")



        self.start_btn = ctk.CTkButton(self.file_frame, text="START WINDING", fg_color="green", state="disabled", command=self.start_print_thread)

        self.start_btn.grid(row=1, column=0, padx=5, pady=5)



        self.pause_btn = ctk.CTkButton(self.file_frame, text="PAUSE", fg_color="orange", state="disabled", command=self.toggle_pause)

        self.pause_btn.grid(row=1, column=1, padx=5, pady=5)



        self.reset_btn = ctk.CTkButton(self.file_frame, text="RESET TO START", fg_color="#4a4a4a", state="disabled", command=self.reset_print)

        self.reset_btn.grid(row=1, column=2, padx=5, pady=5)



        self.stop_btn = ctk.CTkButton(self.file_frame, text="EMERGENCY STOP", fg_color="red", state="disabled", command=self.stop_print)

        self.stop_btn.grid(row=1, column=3, padx=5, pady=5)



        self.frame_btn = ctk.CTkButton(self.file_frame, text="FRAME (1 LOOP)", fg_color="#8b008b", hover_color="#680068", command=self.run_frame)

        self.frame_btn.grid(row=1, column=4, padx=5, pady=5)



        self.progress_bar = ctk.CTkProgressBar(self.file_frame)

        self.progress_bar.grid(row=2, column=0, columnspan=5, padx=10, pady=10, sticky="ew")

        self.progress_bar.set(0)



        # -- 4. Terminal Output --

        self.terminal = ctk.CTkTextbox(self.main_frame)

        self.terminal.grid(row=3, column=0, padx=10, pady=10, sticky="nsew")

        self.log_to_terminal("Welcome! Connect to a port to begin.")



        # -- 5. LIVE TENSION PLOT --

        self.plot_frame = ctk.CTkFrame(self.main_frame, fg_color="#2b2b2b")

        self.plot_frame.grid(row=3, column=1, padx=10, pady=10, sticky="nsew")

       

        self.fig, self.ax = plt.subplots(figsize=(5, 3), dpi=100)

        self.fig.patch.set_facecolor('#2b2b2b')

        self.ax.set_facecolor('#2b2b2b')

        self.ax.tick_params(colors='white')

        self.ax.xaxis.label.set_color('white')

        self.ax.yaxis.label.set_color('white')

       

        self.ax.set_title("Live Loadcell Tension (Grams)", color='white')

       

        self.line, = self.ax.plot(self.plot_data_x, self.plot_data_y, color='#1f538d', linewidth=2, label='Current Tension')

        self.legend = self.ax.legend(loc='upper right', facecolor='#2b2b2b', edgecolor='white', labelcolor='white', fontsize='small')



        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_frame)

        self.canvas.get_tk_widget().pack(fill="both", expand=True)



        threading.Thread(target=self.serial_listener_thread, daemon=True).start()

        self.update_plot()    

        self.poll_loadcell()  



    # --- GENERATING THE G-CODE (BACKGROUND) ---

    def generate_and_load_gcode(self):

        # 300 loops for standard generation

        self._build_and_load_gcode("helical_winding_factor_tuning.gcode", 300)



    def run_frame(self):

        if not self.serial_conn or not self.serial_conn.is_open:

            self.log_to_terminal("ERROR: Connect to the machine first for a Frame test.")

            return

        if self.is_printing:

            self.log_to_terminal("ERROR: Machine is already winding.")

            return



        self.log_to_terminal("=== FRAME TEST: GENERATING 1 LOOP ===")

        # Temporarily create gcode with just 1 loop

        success = self._build_and_load_gcode("frame_test.gcode", 1)

       

        if success:

            self.start_print_thread()



    def _build_and_load_gcode(self, bestandsnaam, aantal_herhalingen):

        try:

            # Get values from GUI

            x_homing = float(self.var_x_homing.get())

            y_homing = float(self.var_y_homing.get())

            offset = float(self.var_offset.get())

            offset_y = float(self.var_offset_y.get())

            radius_bol = float(self.var_radius_bol.get())

            factor_opschuiven = float(self.var_factor.get())

            base_lengte_recht = float(self.var_lengte_recht.get())



            # Fixed variables

            TOOL_DOORN = "T0"

            TOOL_OOG   = "T1"

            hoek_start  = 15

            hoek_keer   = 160

            hoek_begin  = 0

            snelheid_x = 2000

            snelheid_oog = 4500

            diameter_doorn = 60.0

            hoek_winding = 15

            draad_dikte = 3.0

            bol_y = 60

            straal_doorn = 3

            segmenten = 15

            TARGET_TENSION = 119000

            snelheid_rotatie_solo = 3000

            basis_tip_rotatie = 180



            # Calculations

            lengte_recht = base_lengte_recht + offset

            x_links_buiten = -radius_bol

            x_links_binnen = 0

            x_rechts_binnen = lengte_recht

            x_rechts_buiten = lengte_recht + radius_bol

            afstand_x_totaal = radius_bol * 2 + lengte_recht

            y_minder = bol_y - offset_y - straal_doorn



            omtrek = diameter_doorn * math.pi

            hoek_rad = math.radians(hoek_winding)

            oppervlakte_afstand = afstand_x_totaal * math.tan(hoek_rad)



            basis_rondjes = oppervlakte_afstand / omtrek

            e_bol = (basis_rondjes * 360) * (radius_bol / afstand_x_totaal)

            e_recht = (basis_rondjes * 360) * (lengte_recht / afstand_x_totaal)



            graden_per_draaddikte = (draad_dikte / omtrek) * 360

            extra_graden = (graden_per_draaddikte * factor_opschuiven) / 2

            extra_spanning_rotatie = basis_tip_rotatie + extra_graden



            # Write File

            with open(bestandsnaam, 'w') as f:

                f.write("; --- 1. SETUP ---\n")

                f.write("G21\n")        

                f.write("G90\n")        

                f.write("M302 P1\n")

                f.write("M302 S0\n")    

                f.write("M211 S0\n")    

                f.write("M201 E5000\n")

               

                f.write("\n; --- 2. HOMING Y (FIRST) THEN X ---\n")

                f.write("G28 Y\n")

                f.write("M400\n")

                f.write("G28 X\n")

                f.write("M400\n")

                f.write("G4 P1000\n")  



                f.write("\n; --- 3. Move to mandrel start position ---\n")

                f.write(f"G1 X{x_homing} F{snelheid_x}\n")

                f.write("M400\n")

                f.write(f"G1 Y{y_homing} F2000\n")

                f.write("M400\n")

                f.write("G4 P1000\n")



                f.write("\n; --- 4. Set Zero point ---\n")

                f.write(f"{TOOL_DOORN}\n")

                f.write("G92 E0\n")

                f.write(f"{TOOL_OOG}\n")

                f.write("G92 E0\n")

                f.write(f"G92 X{x_links_buiten} Y{y_minder} Z0\n")



                f.write(f"; --- AUTO TENSIONING TO {TARGET_TENSION} ---\n")

                f.write(f"M700 S{TARGET_TENSION}\n")

                f.write("M400\n")

                f.write("G4 P200\n")

                f.write("; ------------------------------------------\n")



                for i in range(aantal_herhalingen):

                    f.write(f"\n; =======================================\n")

                    f.write(f"; ROUND {i+1} OF {aantal_herhalingen}\n")

                    f.write(f"; =======================================\n")



                    f.write(f"; --- 1. Left Dome OUT (Curve) ---\n")

                    f.write(f"{TOOL_DOORN}\n")

                    f.write("G92 E0\n")

                    for s in range(1, segmenten + 1):

                        hoek_graden = 90 - (s * (90 / segmenten))

                        rad = math.radians(hoek_graden)

                        x_pos = -radius_bol * math.sin(rad)

                        y_pos = y_minder * math.sin(rad)

                        e_pos = (s / segmenten) * e_bol

                        f.write(f"G1 X{x_pos:.2f} Y{y_pos:.2f} E{e_pos:.2f} F{snelheid_x}\n")



                    f.write(f"; --- 2. Turn Eye to RIGHT ---\n")

                    f.write(f"{TOOL_OOG}\n")

                    if i == 0:

                        f.write(f"G92 E{hoek_begin} ; First round: Eye was flat\n")

                    else:

                        f.write(f"G92 E{hoek_keer} ; Next rounds: Eye was pointing left\n")

                    f.write(f"G1 E{hoek_start} F{snelheid_oog}\n")

 

                    f.write(f"; --- 3. Forward Straight ---\n")

                    f.write(f"{TOOL_DOORN}\n")

                    f.write("G92 E0\n")

                    f.write(f"G1 X{x_rechts_binnen} Y0 E{e_recht:.2f} F{snelheid_x}\n")



                    f.write(f"; --- 4. Right Dome IN (Curve) ---\n")

                    f.write("G92 E0\n")

                    for s in range(1, segmenten + 1):

                        hoek_graden = s * (90 / segmenten)

                        rad = math.radians(hoek_graden)

                        x_pos = lengte_recht + (radius_bol * math.sin(rad))

                        y_pos = y_minder * math.sin(rad)

                        e_pos = (s / segmenten) * e_bol

                        f.write(f"G1 X{x_pos:.2f} Y{y_pos:.2f} E{e_pos:.2f} F{snelheid_x}\n")

 

                    f.write(f"; --- 5. Extra Tension ---\n")

                    f.write("G92 E0\n")

                    f.write(f"G1 E{extra_spanning_rotatie:.2f} F{snelheid_rotatie_solo}\n")

     

                    f.write(f"; --- 6. Right Dome OUT (Curve) ---\n")

                    f.write("G92 E0\n")

                    for s in range(1, segmenten + 1):

                        hoek_graden = 90 - (s * (90 / segmenten))

                        rad = math.radians(hoek_graden)

                        x_pos = lengte_recht + (radius_bol * math.sin(rad))

                        y_pos = y_minder * math.sin(rad)

                        e_pos = (s / segmenten) * e_bol

                        f.write(f"G1 X{x_pos:.2f} Y{y_pos:.2f} E{e_pos:.2f} F{snelheid_x}\n")

 

                    f.write(f"; --- 7. Turn Eye to LEFT ---\n")

                    f.write(f"{TOOL_OOG}\n")

                    f.write(f"G92 E{hoek_start}\n")

                    f.write(f"G1 E{hoek_keer} F{snelheid_oog}\n")

 

                    f.write(f"; --- 8. Backward Straight ---\n")

                    f.write(f"{TOOL_DOORN}\n")

                    f.write("G92 E0\n")

                    f.write(f"G1 X{x_links_binnen} Y0 E{e_recht:.2f} F{snelheid_x}\n")

   

                    f.write(f"; --- 9. Left Dome IN (Curve) ---\n")

                    f.write("G92 E0\n")

                    for s in range(1, segmenten + 1):

                        hoek_graden = s * (90 / segmenten)

                        rad = math.radians(hoek_graden)

                        x_pos = -radius_bol * math.sin(rad)

                        y_pos = y_minder * math.sin(rad)

                        e_pos = (s / segmenten) * e_bol

                        f.write(f"G1 X{x_pos:.2f} Y{y_pos:.2f} E{e_pos:.2f} F{snelheid_x}\n")

       

                    f.write(f"; --- 10. Extra Tension ---\n")

                    f.write("G92 E0\n")

                    f.write(f"G1 E{extra_spanning_rotatie:.2f} F{snelheid_rotatie_solo}\n")

   

                f.write("\n; --- END OF PROGRAM ---\n")    

                f.write("G4 P1000\n")

                f.write("M84\n")



            # Automatically load file into GUI gcode lines

            with open(bestandsnaam, 'r') as file:

                self.gcode_lines = file.readlines()



            self.current_line_index = 0

            self.progress_bar.set(0)



            self.file_label.configure(text=f"Loaded: {bestandsnaam} ({len(self.gcode_lines)} lines, {aantal_herhalingen} loops)")

            self.start_btn.configure(state="normal")

            self.pause_btn.configure(state="disabled")

            self.reset_btn.configure(state="disabled")

            self.stop_btn.configure(state="disabled")



            self.log_to_terminal(f"Success! {bestandsnaam} created with {aantal_herhalingen} loops.")

            return True



        except ValueError:

            self.log_to_terminal("ERROR: Please enter valid numbers only (use dots, not commas).")

            return False

        except Exception as e:

            self.log_to_terminal(f"Generation error: {e}")

            return False



    # --- CONNECTION FUNCTIONS ---

    def get_com_ports(self):

        ports = serial.tools.list_ports.comports()

        return [port.device for port in ports] if ports else ["No ports found"]



    def refresh_ports(self):

        self.port_dropdown.configure(values=self.get_com_ports())

        self.port_var.set("Select Port")



    def toggle_connection(self):

        if self.serial_conn and self.serial_conn.is_open:

            self.serial_conn.close()

            self.connect_btn.configure(text="Connect", fg_color="green")

            self.log_to_terminal("Connection closed.")

        else:

            poort = self.port_var.get()

            baudrate = int(self.baud_var.get())

            if poort and "No" not in poort and "Select" not in poort:

                try:

                    self.serial_conn = serial.Serial(poort, baudrate, timeout=0.1)

                    time.sleep(2)

                    self.connect_btn.configure(text="Disconnect", fg_color="red")

                    self.log_to_terminal(f"Connected to {poort} at {baudrate} baud.")

                except Exception as e:

                    self.log_to_terminal(f"Connection error: {e}")

            else:

                self.log_to_terminal("Please select a COM port first.")



    def log_to_terminal(self, text):

        self.terminal.insert("end", text + "\n")

        self.terminal.see("end")



    # --- THE LISTENER THREAD (HEARTBEAT) ---

    def serial_listener_thread(self):

        while True:

            if self.serial_conn and self.serial_conn.is_open:

                try:

                    if self.serial_conn.in_waiting > 0:

                        line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()

                        if line:

                            if line.startswith("ok"):

                                self.ok_received = True

                               

                            # NOTE: Do NOT translate the string "| Spanning:" here unless

                            # the Arduino firmware is also changed to send English text!

                            elif "| Spanning:" in line:

                                try:

                                    waarde_str = line.split("| Spanning:")[1].strip()

                                    waarde_str = waarde_str.replace("g", "").replace("G", "").strip()

                                   

                                    waarde = float(waarde_str)

                                    self.plot_data_y.append(waarde)

                                    self.plot_data_y.pop(0)

                                except Exception as e:

                                    pass

                           

                            else:

                                if line != "echo:" and "Meting in Gram gestart..." not in line and "Ruwe waarde:" not in line:

                                    self.terminal.insert("end", f"RAMPS: {line}\n")

                                    self.terminal.see("end")

                except Exception:

                    pass

            time.sleep(0.01)



    def poll_loadcell(self):

        if self.serial_conn and self.serial_conn.is_open and not self.is_printing:

            if time.time() - self.last_jog_time > 1.5:

                try:

                    self.serial_conn.write(b"M700\n")

                except:

                    pass

        self.after(1000, self.poll_loadcell)



    def update_plot(self):

        self.line.set_ydata(self.plot_data_y)

        self.ax.relim()

        self.ax.autoscale_view()

        self.canvas.draw()

        self.after(100, self.update_plot)



    # --- G-CODE & PRINTING FUNCTIONS ---

    def send_gcode(self, gcode):

        self.log_to_terminal(f"> {gcode}")

        if self.serial_conn and self.serial_conn.is_open:

            try:

                self.serial_conn.write((gcode + "\n").encode('utf-8'))

            except Exception as e:

                self.log_to_terminal(f"Sending error: {e}")



    def jog_axis(self, axis, distance, tool=None, speed=2000):

        if not self.is_printing or self.is_paused:

            self.last_jog_time = time.time()

           

            if tool:

                self.send_gcode(tool)

            self.send_gcode("G91")

            self.send_gcode(f"G1 {axis}{distance} F{speed}")

            self.send_gcode("G90")



    # --- START, PAUSE, RESET, AND STOP LOGIC ---

    def start_print_thread(self):

        if not self.serial_conn or not self.serial_conn.is_open:

            self.log_to_terminal("ERROR: Please connect to the machine first.")

            return



        self.is_printing = True

        self.is_paused = False

        self.start_btn.configure(state="disabled")

        self.frame_btn.configure(state="disabled")

        self.pause_btn.configure(state="normal", text="PAUSE", fg_color="orange")

        self.reset_btn.configure(state="disabled")

        self.stop_btn.configure(state="normal")

       

        self.log_to_terminal("=== WINDING PROGRAM STARTED / RESUMED ===")

        threading.Thread(target=self.print_loop, daemon=True).start()



    def toggle_pause(self):

        if self.is_printing:

            self.is_paused = not self.is_paused

            if self.is_paused:

                self.pause_btn.configure(text="RESUME", fg_color="green")

                self.reset_btn.configure(state="normal")

                self.log_to_terminal("--- PROGRAM PAUSED ---")

            else:

                self.pause_btn.configure(text="PAUSE", fg_color="orange")

                self.reset_btn.configure(state="disabled")

                self.log_to_terminal("--- PROGRAM RESUMED ---")



    def reset_print(self):

        self.is_printing = False

        self.is_paused = False

        self.current_line_index = 0

        self.progress_bar.set(0)

       

        self.start_btn.configure(state="normal")

        self.frame_btn.configure(state="normal")

        self.pause_btn.configure(state="disabled", text="PAUSE", fg_color="orange")

        self.reset_btn.configure(state="disabled")

        self.stop_btn.configure(state="disabled")

        self.log_to_terminal("=== PROGRAM RESET TO START ===")



    def stop_print(self):

        self.is_printing = False

        self.is_paused = False

        self.current_line_index = 0

        self.progress_bar.set(0)

       

        self.start_btn.configure(state="normal")

        self.frame_btn.configure(state="normal")

        self.pause_btn.configure(state="disabled", text="PAUSE")

        self.reset_btn.configure(state="disabled")

        self.stop_btn.configure(state="disabled")

        self.log_to_terminal("=== EMERGENCY STOP PRESSED: PROGRAM CANCELLED ===")



    def print_loop(self):

        total_lines = len(self.gcode_lines)

        while self.current_line_index < total_lines:

            if not self.is_printing:

                break

            if self.is_paused:

                time.sleep(0.1)

                continue



            line = self.gcode_lines[self.current_line_index]

            clean_line = line.strip()

            if not clean_line or clean_line.startswith(";"):

                self.current_line_index += 1

                continue

            if ";" in clean_line:

                clean_line = clean_line.split(";")[0].strip()



            self.ok_received = False

            self.send_gcode(clean_line)

            while not self.ok_received and self.is_printing and not self.is_paused and self.serial_conn and self.serial_conn.is_open:

                time.sleep(0.01)

            self.current_line_index += 1

            progress = self.current_line_index / total_lines

            self.progress_bar.set(progress)



        if self.current_line_index >= total_lines:

            self.is_printing = False

            self.is_paused = False

            self.current_line_index = 0

            self.start_btn.configure(state="normal")

            self.frame_btn.configure(state="normal")

            self.pause_btn.configure(state="disabled", text="PAUSE")

            self.reset_btn.configure(state="disabled")

            self.stop_btn.configure(state="disabled")

            self.log_to_terminal("=== WINDING PROGRAM FINISHED ===")



if __name__ == "__main__":

    app = WindingMachineGUI()

    app.mainloop()
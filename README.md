# 4-Axis Filament Winding Machine

This repository contains all the design files and software for a low-cost filament winding machine, developed as part of a Bachelor’s Thesis at the **Vrije Universiteit Brussel (VUB)**.

## 🎓 Project Context
- **Institution:** Vrije Universiteit Brussel (VUB)
- **Faculty:** Engineering Technology (Industriële Wetenschappen)
- **Authors:** Joachim Claessens & Floriano De Busschere
- **Academic Year:** 2025-2026

## 🚀 Key Features
- **4-Axis Control:** Synchronized movement for complex winding patterns (cylindrical & hemispherical).
- **Custom Firmware:** Modified Marlin 2.x with a custom `M700` command for real-time tension monitoring.
- **Tension Feedback:** Integrated load cell (HX711) with live data visualization in the GUI.
- **Affordable Design:** Constructed using 3mm MDF, 3D-printed parts, and standard NEMA 17 motors.

## 📂 Repository Structure
- **/CAD**: Contains Autodesk Inventor assembly and part files, as well as universal STEP files.
- **/Software/Marlin**: The customized firmware for the Arduino Mega + RAMPS 1.4.
- **/Software/GUI**: Python-based control dashboard and G-code generator.

## 🛠 Setup & Installation
1. **Firmware:** Flash the Marlin folder to your Arduino Mega using VS Code + PlatformIO.
2. **GUI:** Run the Python script in the `/GUI` folder (requires `pyserial` and `matplotlib`).
3. **Mechanical:** Follow the step-by-step manual in the thesis report to assemble the MDF and 3D-printed components.

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

# ☀️ Arusha 45 kW Solar Farm — 3D Digital Twin

Welcome! This repository hosts a real-time, interactive **3D Digital Twin** of a 10×10 single-axis solar tracking array modeled for **Arusha, Tanzania (`3.39° S, 36.68° E`)**.

Built from the ground up using **Blender 4.2 Python (`bpy` / `bmesh`)** and deployed to the web with **Three.js (WebGL / glTF 2.0)**, this project bridges procedural 3D graphics engineering, solar physics, and real-time browser telemetry.

---

### 🚀 Key Engineering Features
* **Procedural 3D Architecture (`bmesh` & Collection Instancing):** All 100 solar trackers (2,400 individual photovoltaic cells, torque tubes, aluminum frames, concrete foundations, and graded terrain) are generated purely via Python code using shared mesh datablocks—keeping the entire animated 3D web asset under **0.85 MB**.
* **Astronomical Sun-Tracking & Backtracking:** Replaces static animation with real solar elevation and azimuth calculations for Arusha (`-3.3869° S, 36.6830° E`), automatically engaging **anti-shading backtracking** during early morning and late afternoon hours so adjacent rows never cast shadows on one another.
* **Synchronized Driver Rigging:** A single master controller drives all 100 tracker tilt assemblies simultaneously via Blender drivers.
* **Interactive WebGL Telemetry HUD:** Explore the 3D scene at 60 FPS in any browser, scrub across a 12-hour solar day (`06:00 – 18:00`), switch camera presets (`Overview`, `Tracker`, `Top`), and monitor live solar elevation, tracker tilt angles, and estimated farm power output (`kW`).

---

### 🛠️ Tech Stack
* **3D Procedural Generation & Rigging:** Blender 4.2 LTS, Python (`bpy`, `bmesh`, `mathutils`)
* **Materials & Rendering:** Procedural PBR Shader Nodes, EEVEE Next, AgX Color Management
* **Real-Time Web & XR Delivery:** glTF 2.0 (`.glb`), Three.js, HTML5 / CSS3
* **Development Workflow:** AI-assisted engineering & headless CLI automation

---

### 🎮 How to Explore
1. **Launch the Live 3D Twin:** Open the GitHub Pages link in the **About** section of this repository.
2. **Navigate in 3D:** Left-click + drag to orbit, scroll to zoom, and right-click + drag to pan.
3. **Simulate the Solar Day:** Use the **Solar Timeline** slider or **Play/Pause** button to observe real-time sun movement, shadow behavior, and automatic backtracking.

---

### 🤝 Connect & Collaborate
Feel free to explore the simulation, fork the project, or reach out if you are interested in **3D Digital Twins, procedural Python pipelines, renewable energy simulation, or real-time WebGL/XR development**.

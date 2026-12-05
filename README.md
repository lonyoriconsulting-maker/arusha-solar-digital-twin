# ☀️ Arusha 45 kW Solar Farm — 3D Digital Twin

[![Live Demo](https://shields.io)](https://github.io)
[![Blender](https://shields.io)](https://blender.org)
[![Three.js](https://shields.io)](https://threejs.org)

An interactive 3D simulation of a 10×10 single-axis solar tracking farm in Arusha, Tanzania (`3.39° S, 36.68° E`), procedurally generated via Blender's Python API and rendered in the browser with Three.js.

👉 **[Open the Live 3D Simulation](https://github.io/lonyoriconsulting-maker/arusha-solar-digital-twin/)**

### Key Features
* **Procedural Generation:** Built using Python (`bmesh`), keeping the entire animated 3D scene under **0.85 MB** for fast browser loading.
* **Real Sun Tracking & Backtracking:** Tracks Arusha's daily sun path and automatically adjusts angles during early morning and late afternoon to prevent row shading.
* **Interactive Controls:** Scrub through daily timelines, switch camera views (**Overview**, **Tracker**, **Top**), and monitor live power estimates (`kW`).

### Tech Stack & Exploration
* **Modeling & Code:** Blender 4.2 LTS, Python (`bpy`, `bmesh`, `mathutils`), Procedural PBR Shaders
* **Web Delivery:** Three.js, glTF 2.0 (`.glb`), HTML5 / CSS3
* **Usage:** Orbit with left-click, zoom with scroll, pan with right-click, or use the timeline slider to test tracker movement from sunrise to sunset.

### Get in Touch
Open an issue, fork the repository, or reach out if you work on renewable energy, 3D visualization, or Python automation!

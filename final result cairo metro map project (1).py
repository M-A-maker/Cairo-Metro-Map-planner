# cairo_metro_gui_real_geometry.py
# Cairo Metro GUI with real-geometry layout (schematic-style),
# large canvas, clean labels, double-ring interchanges, zoom/pan,
# and distance-based fares.

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QPushButton, QTextEdit, QGraphicsView, QGraphicsScene
)
from PySide6.QtGui import QPen, QBrush, QColor, QPainterPath, QFont, QPainter, QTransform
from PySide6.QtWidgets import QGraphicsEllipseItem, QGraphicsPathItem, QGraphicsSimpleTextItem
from PySide6.QtCore import QPointF, Qt
import sys

# Colors aligned to official styling
LINE_COLORS = {
    1: QColor("#CE1E1B"),  # Line 1 (Red)
    2: QColor("#1E88E5"),  # Line 2 (Blue)
    3: QColor("#43A047"),  # Line 3 (Green)
}
LABEL_COLOR = QColor("#B0BEC5")
LABEL_COLOR_INTERCHANGE = QColor("#FFE082")
STATION_FILL = QColor("#EAEFF7")
BG_COLOR = "#0F1216"

# These are the VIP stations (Interchanges).
# Used a SET {} here cuz searching a set is instant (O(1) baby), unlike a slow list.
INTERCHANGES = {"Sadat", "Shohadaa", "Attaba", "Nasser", "Kit Kat"}

# Large canvas to avoid clutter
SCENE_W, SCENE_H = 1800, 1100

# LINE 1 DATA: Using a LIST [] to keep the order strict (distance math relies on this sequence).
# Inside are TUPLES () to lock the data (Immutable) so I don't accidentally mess up coords while coding.

LINE_1_STATIONS = [
    ("Helwan", 260, 980),
    ("Ain Helwan", 260, 940),
    ("Wadi Hof", 260, 900),
    ("Hadayek Helwan", 260, 860),
    ("El-Maasara", 260, 820),
    ("Tora El-Asmant", 260, 780),
    ("Tora El-Balad", 260, 740),
    ("Kozzika", 260, 700),
    ("Maadi", 300, 660),                 # Slight bend right for visuals
    ("Hadayek El Maadi", 340, 640),
    ("Dar El-Salam", 380, 620),
    ("El-Zahraa", 430, 610),
    ("Mar Girgis", 480, 610),            # short flat segment
    ("El-Malek El-Saleh", 530, 620),
    ("Al Sayyida Zeinab", 560, 600),
    ("Saad Zaghloul", 590, 570),
    ("Sadat", 620, 540),                # Interchange w/ L2
    ("Nasser", 650, 510),               # Interchange w/ L3
    ("Orabi", 680, 490),
    ("Shohadaa", 710, 470),             # Interchange w/ L2
    ("Ghamra", 740, 460),
    ("El-Demerdash", 780, 455),
    ("Manshiet El Sadr", 820, 460),
    ("Kobri El Qobba", 860, 480),
    ("Hammamat El Qobba", 900, 500),
    ("Saray El Qobba", 940, 520),
    ("Hadayeq El Zaitoun", 980, 540),
    ("Helmeyet El Zaitoun", 1020, 560),
    ("El-Matareyya", 1060, 580),
    ("Ain Shams", 1110, 600),
    ("Ezbet El Nakhl", 1160, 620),
    ("El Marg", 1210, 640),
    ("New El Marg", 1260, 660),
]
# LINE 2 DATA: Same deal, list of tuples. Order is key here too.
LINE_2_STATIONS = [
    ("Shubra El Kheima", 520, 240),
    ("Koliet El Zeraa", 540, 280),
    ("Mezallat", 560, 320),
    ("Khalafawy", 580, 360),
    ("Rod El Farag", 600, 400),
    ("Masarra", 610, 450),
    ("Shohadaa", 710, 470),             # Synced coords with L1
    ("Attaba", 760, 520),               # Interchange w/ L3
    ("Mohamed Naguib", 730, 560),
    ("Sadat", 620, 540),                 # Synced coords with L1
    ("Opera", 580, 560),
    ("Dokki", 540, 600),
    ("Bohooth", 500, 640),
    ("Cairo University", 480, 700),
    ("Faisal", 460, 760),
    ("Giza", 440, 820),
    ("Omraniya", 420, 860),
    ("Sakiat Mekki", 400, 900),
    ("El Monib", 380, 950),
]
# LINE 3 DATA: Short list but still gotta be accurate.
LINE_3_STATIONS = [
    ("Adly Mansour", 1400, 240),
    ("El Nozha", 1340, 260),
    ("Alf Maskan", 1280, 300),
    ("Stadium", 1220, 340),
    ("Abbassia", 1100, 400),
    ("Attaba", 760, 520),                # Synced w/ L2
    ("Nasser", 650, 510),               # Synced w/ L1
    ("Maspero", 600, 520),
    ("Kit Kat", 560, 540),
]

# THE BUILDER: This function turns my dumb raw tuples above into smart Dictionary objects.
# Runs once at startup to organize everything.
def build_stations():
    stations = []
      # Loop through Line 1 raw data
    for name, x, y in LINE_1_STATIONS:
          # Creating a Dictionary here so I can call data by name (e.g., s['x']) instead of confusing index s[1]
        stations.append({"name": name, "line": 1, "x": x, "y": y,
                         # Smart check: If name is in the VIP set, mark it True. No manual typing needed.
                         "crossover": name in INTERCHANGES})
    for name, x, y in LINE_2_STATIONS:
           # Loop through Line 2
        stations.append({"name": name, "line": 2, "x": x, "y": y,
                         "crossover": name in INTERCHANGES})
    for name, x, y in LINE_3_STATIONS:
         
    # Loop through Line 3
        stations.append({"name": name, "line": 3, "x": x, "y": y,
                         "crossover": name in INTERCHANGES})
    return stations

STATIONS = build_stations() # The Master List: Holds all the smart station objects now.

# HELPER 1: Filters the big list.
# Used list comprehension (one-liner) to grab just the stations for a specific line.
# Needed this for the drawing tool so it doesn't mix up lines.
def stations_on_line(line_id):
    return [s for s in STATIONS if s["line"] == line_id]

 # HELPER 2: Gets just the names.
 # I used this to fill up the Dropdown menus (ComboBox) in the UI.
def station_names_on_line(line_id):
    return [s["name"] for s in STATIONS if s["line"] == line_id]

 # HELPER 3: The Search Engine.
 # Using 'next()' to find the FIRST match and stop looking immediately. Efficient.
 # Returns 'None' if not found so the app doesn't crash on typos.
def station_record(name):
    return next((s for s in STATIONS if s["name"] == name), None)

# HELPER 4: The Math Guy. Gets the "seat number" (index) of a station.
# Needed this to calculate distance (Index B - Index A).
def index_on_line(line_id, name):
    names = station_names_on_line(line_id)
    return names.index(name)

# Custom view enabling antialiasing, zoom and pan
class MetroView(QGraphicsView):
   # Custom QGraphicsView for displaying the metro map.
    #Enables smooth rendering with antialiasing.
    # Allows drag-to-scroll navigation.
    # Supports zooming and panning with mouse for a better experience
    # Sets background color and scene dimensions.
    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHint(QPainter.Antialiasing, True)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        # Fit initial view
        self.setSceneRect(0, 0, SCENE_W, SCENE_H)
        self.setBackgroundBrush(QBrush(QColor(BG_COLOR)))

    def wheelEvent(self, event):
         # Handles mouse wheel events for zooming in/out on the metro map.
         # - Reads the scroll angle from the mouse wheel.
         # - If the wheel is scrolled up (positive angle), zooms in by a factor of 1.15.
         # - If the wheel is scrolled down (negative angle), zooms out by a factor of 1/1.15.
         #- Uses QGraphicsView's scale() method to apply the zoom transformation.
    
        angle = event.angleDelta().y()
        factor = 1.15 if angle > 0 else 1/1.15
        self.scale(factor, factor)

class MetroGUI(QMainWindow):
      # Main application window for the Cairo Metro Planner.
     #Sets up the GUI layout (left panel with controls, right panel with map for a clear easy view).
     # Provides dropdowns for selecting start and end stations.
     # Displays the metro map using QGraphicsScene and QGraphicsView.
     #Includes a button to find routes and a text area to show results.
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Cairo Metro Planner — Real Geometry")
        self.resize(1920, 1200)
        # Apply custom stylesheet for consistent UI design
        self.setStyleSheet(f"""
            QMainWindow {{ background-color: {BG_COLOR}; }}
            QLabel {{ color: #EAEFF7; font-family: 'Segoe UI'; }}
            QComboBox {{
                background: #1A2029; color: #EAEFF7;
                border: 1px solid #2A3240; border-radius: 10px; padding: 8px;
            }}
            QPushButton {{
                background:#1E88E5; color:#FFFFFF;
                border:none; border-radius:10px; padding:10px 16px;
                font-weight:bold;
            }}
            QPushButton:hover {{ background:#1565C0; }}
            QTextEdit {{
                background:#151A21; color:#EAEFF7;
                border:1px solid #242B36; border-radius:12px; padding:12px;
                font-family:'Segoe UI'; font-size:13px;
            }}
        """)

           #root  a plain QWidget that acts as the container for everything inside the window
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)  #layout defines how the widgets are arranged inside the window 

         # Left control panel
        left = QVBoxLayout()
        layout.addLayout(left, 1)

        title = QLabel("🚅 Cairo Metro Planner")
        title.setStyleSheet("font-size:22px; font-weight:bold; color:#FFFFFF;")
        left.addWidget(title)

          # Dropdowns for start and end stations to avoid typos and errors
        self.combo_start = QComboBox()
        self.combo_end = QComboBox()
        self.combo_start.addItem("Select start station...")
        self.combo_end.addItem("Select final station...")

          # Populate dropdowns with station names
        for s in STATIONS:
            self.combo_start.addItem(s["name"])
            self.combo_end.addItem(s["name"])
        left.addWidget(QLabel("Start station"))
        left.addWidget(self.combo_start)
        left.addWidget(QLabel("Final station"))
        left.addWidget(self.combo_end)

         # Route finding button
        self.btn = QPushButton("Find route")
        self.btn.clicked.connect(self.find_route)   # Connects to route-finding logic
        left.addWidget(self.btn)
         # Output text area for route details
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        left.addWidget(self.output, 1)

         # Graphics scene and view for metro map
        self.scene = QGraphicsScene(0, 0, SCENE_W, SCENE_H)
        self.view = MetroView(self.scene)
        layout.addWidget(self.view, 3)

        self.draw_map()

    def draw_polyline(self, line_id):
         # Draws a metro line (polyline) on the map.
         # - Retrieves all stations belonging to the given line ID using stations_on_line().
          # - Creates a QPainterPath starting at the first station.
          # - Connects subsequent stations with straight line segments.
          # - Wraps the path in a QGraphicsPathItem and styles it with:
         #     - Line color based on LINE_COLORS dictionary.
          #     - Thickness of 7 pixels.
         #     - Rounded line caps and joins for smooth appearance.
          # - Adds the polyline item to the QGraphicsScene for rendering.
        line_sts = stations_on_line(line_id)
         # Start path at the first station
        if not line_sts:
            return
        path = QPainterPath(QPointF(line_sts[0]["x"], line_sts[0]["y"]))
        for s in line_sts[1:]: # Draw lines connecting all stations
            path.lineTo(QPointF(s["x"], s["y"]))
        item = QGraphicsPathItem(path)  # Create graphics item for the path
        item.setPen(QPen(LINE_COLORS[line_id], 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        self.scene.addItem(item)  # Add to scene

    def draw_map(self):
     #  Draws the metro map:
     #Calls draw_polyline() for each metro line.
     #Places station markers (ellipse shapes).
     #Labels stations with text (bold for interchange stations).
     # Draw metro lines
        self.draw_polyline(1)
        self.draw_polyline(2)
        self.draw_polyline(3)
         
         
     # Fonts for station labels
        font_normal = QFont("Segoe UI", 11)
        font_bold = QFont("Segoe UI", 11, QFont.Bold)
        # Draw stations with the guidance of the info saved in Stations
        for s in STATIONS:
            x, y = s["x"], s["y"]
            if s.get("crossover"):
                # interchange station
                self.scene.addEllipse(x-11, y-11, 22, 22, QPen(QColor("#FFD54F"), 3), QBrush(Qt.NoBrush))
                self.scene.addEllipse(x-7, y-7, 14, 14, QPen(QColor("#FFD54F"), 2), QBrush(QColor("#FFD54F")))
                label_item = QGraphicsSimpleTextItem(s["name"])
                label_item.setBrush(QBrush(LABEL_COLOR_INTERCHANGE))
                label_item.setFont(font_bold)
            else:  # Normal station
                self.scene.addEllipse(x-6, y-6, 12, 12, QPen(QColor("#0F1216"), 1.5), QBrush(STATION_FILL))
                label_item = QGraphicsSimpleTextItem(s["name"])
                label_item.setBrush(QBrush(LABEL_COLOR))
                label_item.setFont(font_normal)

             # Label placement: to the right with slight vertical offset
            label_item.setPos(x + 14, y - 10)
            self.scene.addItem(label_item)

    # Fare calculation
    
    def distance_same_line(self, line_id, start_name, end_name):
        s_idx = index_on_line(line_id, start_name)
        e_idx = index_on_line(line_id, end_name)
        return abs(e_idx - s_idx)
         # Calculates the distance (number of stations) between two stations on the same metro line.
          # Uses index_on_line() to find the position of each station on the given line.
          #  If either station is not found, returns None.
          #  Otherwise, returns the absolute difference between their indices (station count).
    
         # Parameters:
          #   line_id (int): The metro line ID.
          #  start_name (str): Name of the starting station.
          #  end_name (str): Name of the ending station.
    
           # Returns:
          # int | None: Number of stations between start and end, or None if invalid.
    def shortest_distance_via_interchange(self, s_rec, e_rec):
        s_line = s_rec["line"]  # Find interchange stations common to both lines
        e_line = e_rec["line"]
        candidates = [name for name in INTERCHANGES
                      if name in station_names_on_line(s_line)
                      and name in station_names_on_line(e_line)]
        best = None
        for x in candidates:
            d1 = self.distance_same_line(s_line, s_rec["name"], x)
            d2 = self.distance_same_line(e_line, x, e_rec["name"])
            if d1 is None or d2 is None:
                continue
            total = d1 + d2
            if best is None or total < best:
                best = total
        return best
          # Finds the shortest possible distance between two stations located on different lines,
           # by transferring at an interchange station.
           # - Identifies candidate interchange stations that exist on both lines.
           # - For each candidate, calculates:
           #     d1 = distance from start station to interchange (on start line).
          #     d2 = distance from interchange to end station (on end line).
          # - Chooses the interchange with the minimum total distance (d1 + d2).
          # - Returns the shortest distance found, or None if no valid interchange exists
          # Parameters:
           #     s_rec (dict): Record of the start station (contains line and name).
           #     e_rec (dict): Record of the end station (contains line and name).
         # Returns:
          #     int | None: Shortest distance via interchange, or None if no valid route.
    def calculate_fare(self, start_name, end_name):    # Calculates the metro fare between two stations based on distance rules.
      # - Retrieves station records for start and end stations.
      # - If both stations are on the same line:
     #     → Uses distance_same_line() to calculate distance.
     # - If stations are on different lines:
     #      → Uses shortest_distance_via_interchange() to calculate distance via interchange.
     #     → If no interchange is found, assumes maximum distance (24+ stations).
     # - Applies fare rules based on distance:
      #     • 1–9 stations → 8 EGP
     #     • 10–16 stations → 10 EGP
     #     • 17–23 stations → 15 EGP
     #     • 24+ stations → 20 EGP
     # Parameters:
     #     start_name (str): Name of the starting station.
     #     end_name (str): Name of the ending station.
     # Returns:
      #     int | None: Fare in EGP, or None if stations are invalid.
        s_rec = station_record(start_name)
        e_rec = station_record(end_name)
        if not s_rec or not e_rec:
            return None

        if s_rec["line"] == e_rec["line"]:  # Case 1: Same line
            distance = self.distance_same_line(s_rec["line"], start_name, end_name)
        else:   # Case 2: Different lines → via interchange
            via = self.shortest_distance_via_interchange(s_rec, e_rec)
            distance = via if via is not None else 24  # Default to max fare if no interchange

        if distance is None:
            return None
        if distance <= 9:
            return 8
        if distance <= 16:
            return 10
        if distance <= 23:
            return 15
        return 20

    def find_route(self):
         
          # Finds and displays the best route between two selected stations.
          # - Reads the selected start and end stations from combo boxes.
          # - Validates that both stations are chosen (not placeholders).
         # - Retrieves station records (line and coordinates).
         # - If both stations are on the same line:
         #     → Suggests a direct route.
         # - If stations are on different lines:
          #     → Searches for interchange stations common to both lines.
          #     → Calculates distances along each line to find the optimal transfer point.
          #     → Suggests the best transfer station or a generic interchange if none found.
          # - Calculates fare using calculate_fare() based on distance rules:
           #     • 1–9 stations → 8 EGP
          #     • 10–16 stations → 10 EGP
          #     • 17–23 stations → 15 EGP
          #     • 24+ stations → 20 EGP
          # - Displays formatted route details and fare in the output text box.
        start = self.combo_start.currentText()
        end = self.combo_end.currentText()
         # Validate station selection
        if start.startswith("Select") or end.startswith("Select"):
            self.output.setText("❌ Please choose both start and final stations.")
            return
           # Retrieve station records
        s_rec = station_record(start)
        e_rec = station_record(end)
        if not s_rec or not e_rec:   # Case 1: Same line → direct route
            self.output.setText("⚠️ One of the stations was not found.")
            return

        if s_rec["line"] == e_rec["line"]:   
            route = f"Take Line {s_rec['line']} directly."
        else:
            # Case 2: Different lines → find interchange
            s_line = s_rec["line"]
            e_line = e_rec["line"]
            candidates = [name for name in INTERCHANGES    # Candidate interchange stations

                          if name in station_names_on_line(s_line)
                          and name in station_names_on_line(e_line)]
            best_name, best_total = None, None
            for x in candidates:
                d1 = self.distance_same_line(s_line, s_rec["name"], x)
                d2 = self.distance_same_line(e_line, x, e_rec["name"])
                if d1 is None or d2 is None:
                    continue
                total = d1 + d2
                if best_total is None or total < best_total:
                    best_total, best_name = total, x
                    # Build route description
            route = f"Start on Line {s_line}, transfer at {best_name}, then continue on Line {e_line}." \
                    if best_name else f"Start on Line {s_line} and transfer to Line {e_line} at an interchange."

        fare = self.calculate_fare(start, end) # Calculate fare
           # Display route details
        self.output.setText(
            f"🚉 Start: {start}\n"
            f"🎯 Destination: {end}\n"
            f"🚆 Route: {route}\n"
            f"🎟️ Fare: {fare} EGP (1–9 → 8, 10–16 → 10, 17–23 → 15, 24+ → 20)\n\n"
            f"✨ Have a smooth ride ✨"
        )

def main():
      # Entry point of the application.
      # Initializes QApplication.
      # Creates and shows the MetroGUI window.
     #- Starts the Qt event loop.
    app = QApplication(sys.argv)
    win = MetroGUI()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
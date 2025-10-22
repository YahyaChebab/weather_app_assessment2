import os
import sys
import requests
import sqlite3
import csv
from datetime import datetime, timedelta
from PyQt5 import QtCore, QtGui, QtWidgets
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_KEY")

if not API_KEY:
    raise ValueError("API key not found. Please create a .env file and add your OpenWeather API key.")

API_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
HISTORICAL_URL = "https://api.openweathermap.org/data/2.5/onecall/timemachine"
ICON_URL = "https://openweathermap.org/img/wn/{icon}@2x.png"


class DatabaseManager:
    def __init__(self, db_name="weather_data.db"):
        self.db_name = db_name
        self.init_database()
    
    def init_database(self):
        """Initialize database with weather_records table"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS weather_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                avg_temp REAL,
                min_temp REAL,
                max_temp REAL,
                weather_description TEXT,
                humidity REAL,
                wind_speed REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
    
    def create_record(self, location, start_date, end_date, avg_temp, min_temp, max_temp, 
                     description, humidity, wind_speed):
        """CREATE: Insert new weather record"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO weather_records 
            (location, start_date, end_date, avg_temp, min_temp, max_temp, 
             weather_description, humidity, wind_speed)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (location, start_date, end_date, avg_temp, min_temp, max_temp, 
              description, humidity, wind_speed))
        conn.commit()
        record_id = cursor.lastrowid
        conn.close()
        return record_id
    
    def read_all_records(self):
        """READ: Fetch all records"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, location, start_date, end_date, avg_temp, min_temp, max_temp,
                   weather_description, humidity, wind_speed, created_at, updated_at
            FROM weather_records
            ORDER BY created_at DESC
        """)
        records = cursor.fetchall()
        conn.close()
        return records
    
    def read_record_by_id(self, record_id):
        """READ: Fetch single record by ID"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, location, start_date, end_date, avg_temp, min_temp, max_temp,
                   weather_description, humidity, wind_speed, created_at, updated_at
            FROM weather_records
            WHERE id = ?
        """, (record_id,))
        record = cursor.fetchone()
        conn.close()
        return record
    
    def update_record(self, record_id, location, start_date, end_date, avg_temp, 
                     min_temp, max_temp, description, humidity, wind_speed):
        """UPDATE: Update existing record"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE weather_records
            SET location = ?, start_date = ?, end_date = ?, avg_temp = ?,
                min_temp = ?, max_temp = ?, weather_description = ?,
                humidity = ?, wind_speed = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (location, start_date, end_date, avg_temp, min_temp, max_temp,
              description, humidity, wind_speed, record_id))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    def delete_record(self, record_id):
        """DELETE: Remove record by ID"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM weather_records WHERE id = ?", (record_id,))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    def export_to_csv(self, filename):
        """Export all records to CSV file"""
        records = self.read_all_records()
        if not records:
            return False, "No records to export"
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                # Write header
                writer.writerow([
                    'ID', 'Location', 'Start Date', 'End Date', 
                    'Avg Temp (°C)', 'Min Temp (°C)', 'Max Temp (°C)',
                    'Weather Description', 'Humidity (%)', 'Wind Speed (m/s)',
                    'Created At', 'Updated At'
                ])
                # Write data
                for record in records:
                    writer.writerow(record)
            return True, f"Exported {len(records)} records"
        except Exception as e:
            return False, str(e)


class WeatherApp(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Advanced Weather App — By Yahya Chebab")
        self.setMinimumSize(900, 700)

        self.api_key = API_KEY
        self.db = DatabaseManager()
        self.current_record_id = None

        self._build_ui()

    def _build_ui(self):
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        main_layout = QtWidgets.QHBoxLayout(central)

        # Left panel: Weather query
        left_panel = QtWidgets.QVBoxLayout()
        
        # Header with name and info button
        header_layout = QtWidgets.QHBoxLayout()
        name_label = QtWidgets.QLabel("Weather App - Yahya Chebab")
        name_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
        
        self.info_btn = QtWidgets.QPushButton("ℹ️ About PM Accelerator")
        self.info_btn.clicked.connect(self.show_pm_accelerator_info)
        self.info_btn.setMaximumWidth(200)
        
        header_layout.addWidget(name_label)
        header_layout.addStretch()
        header_layout.addWidget(self.info_btn)
        left_panel.addLayout(header_layout)
        
        # Add separator
        separator = QtWidgets.QFrame()
        separator.setFrameShape(QtWidgets.QFrame.HLine)
        separator.setFrameShadow(QtWidgets.QFrame.Sunken)
        left_panel.addWidget(separator)
        
        # Location input
        loc_group = QtWidgets.QGroupBox("Location")
        loc_layout = QtWidgets.QVBoxLayout()
        self.city_input = QtWidgets.QLineEdit()
        self.city_input.setPlaceholderText("City name, ZIP code, or coordinates (lat,lon)")
        loc_layout.addWidget(self.city_input)
        loc_group.setLayout(loc_layout)
        left_panel.addWidget(loc_group)

        # Date range input
        date_group = QtWidgets.QGroupBox("Date Range (for historical query)")
        date_layout = QtWidgets.QVBoxLayout()
        
        date_form = QtWidgets.QFormLayout()
        self.start_date = QtWidgets.QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QtCore.QDate.currentDate().addDays(-5))
        
        self.end_date = QtWidgets.QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QtCore.QDate.currentDate())
        
        date_form.addRow("Start Date:", self.start_date)
        date_form.addRow("End Date:", self.end_date)
        date_layout.addLayout(date_form)
        
        date_note = QtWidgets.QLabel("Note: Free API tier provides 5-day forecast. Historical data requires paid tier.")
        date_note.setWordWrap(True)
        date_note.setStyleSheet("color: gray; font-size: 10px;")
        date_layout.addWidget(date_note)
        
        date_group.setLayout(date_layout)
        left_panel.addWidget(date_group)

        # Action buttons
        btn_layout = QtWidgets.QHBoxLayout()
        self.search_btn = QtWidgets.QPushButton("Fetch && Save Weather")
        self.search_btn.clicked.connect(self.fetch_and_save_weather)
        
        self.update_btn = QtWidgets.QPushButton("Update Selected")
        self.update_btn.clicked.connect(self.update_selected_record)
        self.update_btn.setEnabled(False)
        
        btn_layout.addWidget(self.search_btn)
        btn_layout.addWidget(self.update_btn)
        left_panel.addLayout(btn_layout)

        # Current weather display
        weather_group = QtWidgets.QGroupBox("Current Weather Info")
        weather_layout = QtWidgets.QVBoxLayout()
        
        icon_temp = QtWidgets.QHBoxLayout()
        self.icon_label = QtWidgets.QLabel()
        self.icon_label.setFixedSize(80, 80)
        self.icon_label.setAlignment(QtCore.Qt.AlignCenter)
        
        self.temp_display = QtWidgets.QLabel("–")
        self.temp_display.setStyleSheet("font-size: 24px; font-weight: bold;")
        
        icon_temp.addWidget(self.icon_label)
        icon_temp.addWidget(self.temp_display)
        icon_temp.addStretch()
        
        weather_layout.addLayout(icon_temp)
        
        details = QtWidgets.QFormLayout()
        self.desc_label = QtWidgets.QLabel("–")
        self.feels_label = QtWidgets.QLabel("–")
        self.humidity_label = QtWidgets.QLabel("–")
        self.wind_label = QtWidgets.QLabel("–")
        
        details.addRow("Description:", self.desc_label)
        details.addRow("Feels like:", self.feels_label)
        details.addRow("Humidity:", self.humidity_label)
        details.addRow("Wind:", self.wind_label)
        
        weather_layout.addLayout(details)
        weather_group.setLayout(weather_layout)
        left_panel.addWidget(weather_group)

        # Status
        self.status = QtWidgets.QLabel("Ready")
        left_panel.addWidget(self.status)
        left_panel.addStretch()

        # Right panel: Database records
        right_panel = QtWidgets.QVBoxLayout()
        
        db_label = QtWidgets.QLabel("Saved Weather Records (CRUD)")
        db_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        right_panel.addWidget(db_label)
        
        # Records table
        self.records_table = QtWidgets.QTableWidget()
        self.records_table.setColumnCount(6)
        self.records_table.setHorizontalHeaderLabels([
            "ID", "Location", "Start Date", "End Date", "Avg Temp (°C)", "Description"
        ])
        self.records_table.horizontalHeader().setStretchLastSection(True)
        self.records_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.records_table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.records_table.itemSelectionChanged.connect(self.on_record_selected)
        right_panel.addWidget(self.records_table)

        # Database action buttons
        db_btn_layout = QtWidgets.QHBoxLayout()
        
        self.refresh_btn = QtWidgets.QPushButton("Refresh Records")
        self.refresh_btn.clicked.connect(self.load_records)
        
        self.delete_btn = QtWidgets.QPushButton("Delete Selected")
        self.delete_btn.clicked.connect(self.delete_selected_record)
        self.delete_btn.setEnabled(False)
        
        self.view_btn = QtWidgets.QPushButton("View Details")
        self.view_btn.clicked.connect(self.view_record_details)
        self.view_btn.setEnabled(False)
        
        self.export_btn = QtWidgets.QPushButton("Export to CSV")
        self.export_btn.clicked.connect(self.export_to_csv)
        
        db_btn_layout.addWidget(self.refresh_btn)
        db_btn_layout.addWidget(self.view_btn)
        db_btn_layout.addWidget(self.delete_btn)
        db_btn_layout.addWidget(self.export_btn)
        right_panel.addLayout(db_btn_layout)

        # Add panels to main layout
        main_layout.addLayout(left_panel, 2)
        main_layout.addLayout(right_panel, 3)

        # Load initial records
        self.load_records()

    def validate_location(self, location):
        """Validate location by making a test API call"""
        try:
            params = {"q": location, "appid": self.api_key, "units": "metric"}
            resp = requests.get(API_URL, params=params, timeout=5)
            resp.raise_for_status()
            data = resp.json()
            return True, data.get("name", location)
        except Exception as e:
            return False, str(e)

    def validate_date_range(self, start_date, end_date):
        """Validate that date range is logical"""
        if start_date > end_date:
            return False, "Start date must be before end date"
        
        if end_date > QtCore.QDate.currentDate():
            return False, "End date cannot be in the future"
        
        days_diff = start_date.daysTo(end_date)
        if days_diff > 365:
            return False, "Date range cannot exceed 365 days"
        
        return True, "Valid"

    def fetch_and_save_weather(self):
        """Fetch weather data and save to database (CREATE operation)"""
        location = self.city_input.text().strip()
        if not location:
            QtWidgets.QMessageBox.warning(self, "Input Required", "Please enter a location.")
            return

        # Validate location
        self.status.setText("Validating location...")
        QtWidgets.QApplication.processEvents()
        
        is_valid, result = self.validate_location(location)
        if not is_valid:
            QtWidgets.QMessageBox.critical(self, "Invalid Location", 
                f"Location validation failed:\n{result}")
            self.status.setText("Location validation failed")
            return
        
        validated_location = result

        # Validate date range
        start = self.start_date.date()
        end = self.end_date.date()
        is_valid, msg = self.validate_date_range(start, end)
        if not is_valid:
            QtWidgets.QMessageBox.warning(self, "Invalid Date Range", msg)
            return

        self.status.setText("Fetching weather data...")
        QtWidgets.QApplication.processEvents()

        try:
            # Fetch current weather
            params = {"q": location, "appid": self.api_key, "units": "metric"}
            resp = requests.get(API_URL, params=params, timeout=8)
            resp.raise_for_status()
            data = resp.json()
            
            # Get coordinates for potential historical data
            lat = data.get("coord", {}).get("lat")
            lon = data.get("coord", {}).get("lon")

            # Fetch forecast data for date range approximation
            forecast_params = {"q": location, "appid": self.api_key, "units": "metric"}
            resp2 = requests.get(FORECAST_URL, params=forecast_params, timeout=8)
            resp2.raise_for_status()
            forecast_data = resp2.json()

            # Process data
            temps = []
            descriptions = []
            humidities = []
            wind_speeds = []

            # Current weather
            main = data.get("main", {})
            temps.append(main.get("temp", 0))
            descriptions.append(data.get("weather", [{}])[0].get("description", ""))
            humidities.append(main.get("humidity", 0))
            wind_speeds.append(data.get("wind", {}).get("speed", 0))

            # Forecast data
            for entry in forecast_data.get("list", []):
                temps.append(entry.get("main", {}).get("temp", 0))
                descriptions.append(entry.get("weather", [{}])[0].get("description", ""))
                humidities.append(entry.get("main", {}).get("humidity", 0))
                wind_speeds.append(entry.get("wind", {}).get("speed", 0))

            # Calculate aggregates
            avg_temp = sum(temps) / len(temps) if temps else 0
            min_temp = min(temps) if temps else 0
            max_temp = max(temps) if temps else 0
            avg_humidity = sum(humidities) / len(humidities) if humidities else 0
            avg_wind = sum(wind_speeds) / len(wind_speeds) if wind_speeds else 0
            common_desc = max(set(descriptions), key=descriptions.count) if descriptions else "N/A"

            # Display current weather
            self.display_current_weather(data)

            # Save to database
            record_id = self.db.create_record(
                location=validated_location,
                start_date=start.toString("yyyy-MM-dd"),
                end_date=end.toString("yyyy-MM-dd"),
                avg_temp=round(avg_temp, 2),
                min_temp=round(min_temp, 2),
                max_temp=round(max_temp, 2),
                description=common_desc,
                humidity=round(avg_humidity, 2),
                wind_speed=round(avg_wind, 2)
            )

            self.status.setText(f"Successfully saved record #{record_id}")
            self.load_records()
            
            QtWidgets.QMessageBox.information(self, "Success", 
                f"Weather data saved to database!\nRecord ID: {record_id}")

        except requests.exceptions.HTTPError as e:
            self.status.setText("API error")
            QtWidgets.QMessageBox.critical(self, "API Error", 
                f"HTTP Error: {e}\nCheck your API key or location.")
        except requests.exceptions.RequestException as e:
            self.status.setText("Network error")
            QtWidgets.QMessageBox.critical(self, "Network Error", 
                f"Could not connect to weather service:\n{e}")
        except Exception as e:
            self.status.setText("Error occurred")
            QtWidgets.QMessageBox.critical(self, "Error", 
                f"Unexpected error:\n{e}")

    def display_current_weather(self, data):
        """Display current weather information"""
        weather = data.get("weather", [{}])[0]
        main = data.get("main", {})
        wind = data.get("wind", {})

        desc = weather.get("description", "–").capitalize()
        temp = main.get("temp")
        feels = main.get("feels_like")
        humidity = main.get("humidity")
        wind_speed = wind.get("speed")

        self.desc_label.setText(desc)
        self.temp_display.setText(f"{temp:.1f} °C" if temp else "–")
        self.feels_label.setText(f"{feels:.1f} °C" if feels else "–")
        self.humidity_label.setText(f"{humidity}%" if humidity else "–")
        self.wind_label.setText(f"{wind_speed} m/s" if wind_speed else "–")

        # Icon
        icon_code = weather.get("icon")
        if icon_code:
            try:
                icon_resp = requests.get(ICON_URL.format(icon=icon_code), timeout=5)
                pix = QtGui.QPixmap()
                pix.loadFromData(icon_resp.content)
                scaled = pix.scaled(self.icon_label.width(), self.icon_label.height(), 
                                  QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
                self.icon_label.setPixmap(scaled)
            except Exception:
                self.icon_label.clear()

    def load_records(self):
        """READ: Load all records from database"""
        records = self.db.read_all_records()
        self.records_table.setRowCount(len(records))
        
        for row, record in enumerate(records):
            self.records_table.setItem(row, 0, QtWidgets.QTableWidgetItem(str(record[0])))
            self.records_table.setItem(row, 1, QtWidgets.QTableWidgetItem(record[1]))
            self.records_table.setItem(row, 2, QtWidgets.QTableWidgetItem(record[2]))
            self.records_table.setItem(row, 3, QtWidgets.QTableWidgetItem(record[3]))
            self.records_table.setItem(row, 4, QtWidgets.QTableWidgetItem(f"{record[4]:.1f}"))
            self.records_table.setItem(row, 5, QtWidgets.QTableWidgetItem(record[7]))
        
        self.records_table.resizeColumnsToContents()

    def on_record_selected(self):
        """Handle record selection"""
        selected = self.records_table.selectedItems()
        if selected:
            self.delete_btn.setEnabled(True)
            self.update_btn.setEnabled(True)
            self.view_btn.setEnabled(True)
            
            # Get record ID
            row = self.records_table.currentRow()
            self.current_record_id = int(self.records_table.item(row, 0).text())
            
            # Load record data into form
            record = self.db.read_record_by_id(self.current_record_id)
            if record:
                self.city_input.setText(record[1])
                self.start_date.setDate(QtCore.QDate.fromString(record[2], "yyyy-MM-dd"))
                self.end_date.setDate(QtCore.QDate.fromString(record[3], "yyyy-MM-dd"))
        else:
            self.delete_btn.setEnabled(False)
            self.update_btn.setEnabled(False)
            self.view_btn.setEnabled(False)
            self.current_record_id = None

    def view_record_details(self):
        """Display detailed information about selected record"""
        if not self.current_record_id:
            return
        
        record = self.db.read_record_by_id(self.current_record_id)
        if not record:
            QtWidgets.QMessageBox.warning(self, "Error", "Record not found")
            return
        
        details = f"""
        <h3>Weather Record Details</h3>
        <table>
        <tr><td><b>ID:</b></td><td>{record[0]}</td></tr>
        <tr><td><b>Location:</b></td><td>{record[1]}</td></tr>
        <tr><td><b>Date Range:</b></td><td>{record[2]} to {record[3]}</td></tr>
        <tr><td><b>Average Temp:</b></td><td>{record[4]:.2f} °C</td></tr>
        <tr><td><b>Min Temp:</b></td><td>{record[5]:.2f} °C</td></tr>
        <tr><td><b>Max Temp:</b></td><td>{record[6]:.2f} °C</td></tr>
        <tr><td><b>Description:</b></td><td>{record[7]}</td></tr>
        <tr><td><b>Humidity:</b></td><td>{record[8]:.2f}%</td></tr>
        <tr><td><b>Wind Speed:</b></td><td>{record[9]:.2f} m/s</td></tr>
        <tr><td><b>Created:</b></td><td>{record[10]}</td></tr>
        <tr><td><b>Updated:</b></td><td>{record[11]}</td></tr>
        </table>
        """
        
        msg = QtWidgets.QMessageBox(self)
        msg.setWindowTitle("Record Details")
        msg.setTextFormat(QtCore.Qt.RichText)
        msg.setText(details)
        msg.exec_()

    def update_selected_record(self):
        """UPDATE: Update the selected record with new data"""
        if not self.current_record_id:
            QtWidgets.QMessageBox.warning(self, "No Selection", "Please select a record to update.")
            return

        location = self.city_input.text().strip()
        if not location:
            QtWidgets.QMessageBox.warning(self, "Input Required", "Please enter a location.")
            return

        # Validate location
        is_valid, result = self.validate_location(location)
        if not is_valid:
            QtWidgets.QMessageBox.critical(self, "Invalid Location", 
                f"Location validation failed:\n{result}")
            return
        
        validated_location = result

        # Validate date range
        start = self.start_date.date()
        end = self.end_date.date()
        is_valid, msg = self.validate_date_range(start, end)
        if not is_valid:
            QtWidgets.QMessageBox.warning(self, "Invalid Date Range", msg)
            return

        # Confirm update
        reply = QtWidgets.QMessageBox.question(self, "Confirm Update",
            f"Update record #{self.current_record_id} with new weather data?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
        
        if reply != QtWidgets.QMessageBox.Yes:
            return

        self.status.setText("Fetching updated weather data...")
        QtWidgets.QApplication.processEvents()

        try:
            # Fetch fresh weather data
            params = {"q": location, "appid": self.api_key, "units": "metric"}
            resp = requests.get(API_URL, params=params, timeout=8)
            resp.raise_for_status()
            data = resp.json()

            forecast_params = {"q": location, "appid": self.api_key, "units": "metric"}
            resp2 = requests.get(FORECAST_URL, params=forecast_params, timeout=8)
            resp2.raise_for_status()
            forecast_data = resp2.json()

            # Process data (same as create)
            temps = []
            descriptions = []
            humidities = []
            wind_speeds = []

            main = data.get("main", {})
            temps.append(main.get("temp", 0))
            descriptions.append(data.get("weather", [{}])[0].get("description", ""))
            humidities.append(main.get("humidity", 0))
            wind_speeds.append(data.get("wind", {}).get("speed", 0))

            for entry in forecast_data.get("list", []):
                temps.append(entry.get("main", {}).get("temp", 0))
                descriptions.append(entry.get("weather", [{}])[0].get("description", ""))
                humidities.append(entry.get("main", {}).get("humidity", 0))
                wind_speeds.append(entry.get("wind", {}).get("speed", 0))

            avg_temp = sum(temps) / len(temps) if temps else 0
            min_temp = min(temps) if temps else 0
            max_temp = max(temps) if temps else 0
            avg_humidity = sum(humidities) / len(humidities) if humidities else 0
            avg_wind = sum(wind_speeds) / len(wind_speeds) if wind_speeds else 0
            common_desc = max(set(descriptions), key=descriptions.count) if descriptions else "N/A"

            # Update database
            success = self.db.update_record(
                record_id=self.current_record_id,
                location=validated_location,
                start_date=start.toString("yyyy-MM-dd"),
                end_date=end.toString("yyyy-MM-dd"),
                avg_temp=round(avg_temp, 2),
                min_temp=round(min_temp, 2),
                max_temp=round(max_temp, 2),
                description=common_desc,
                humidity=round(avg_humidity, 2),
                wind_speed=round(avg_wind, 2)
            )

            if success:
                self.status.setText(f"Successfully updated record #{self.current_record_id}")
                self.load_records()
                QtWidgets.QMessageBox.information(self, "Success", 
                    f"Record #{self.current_record_id} updated successfully!")
            else:
                QtWidgets.QMessageBox.warning(self, "Failed", "Could not update record.")

        except Exception as e:
            self.status.setText("Update failed")
            QtWidgets.QMessageBox.critical(self, "Error", f"Could not update record:\n{e}")

    def delete_selected_record(self):
        """DELETE: Remove the selected record from database"""
        if not self.current_record_id:
            QtWidgets.QMessageBox.warning(self, "No Selection", "Please select a record to delete.")
            return

        # Confirm deletion
        reply = QtWidgets.QMessageBox.question(self, "Confirm Deletion",
            f"Are you sure you want to delete record #{self.current_record_id}?\nThis action cannot be undone.",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
        
        if reply != QtWidgets.QMessageBox.Yes:
            return

        success = self.db.delete_record(self.current_record_id)
        
        if success:
            self.status.setText(f"Deleted record #{self.current_record_id}")
            self.current_record_id = None
            self.load_records()
            self.city_input.clear()
            QtWidgets.QMessageBox.information(self, "Success", "Record deleted successfully!")
        else:
            QtWidgets.QMessageBox.warning(self, "Failed", "Could not delete record.")

    def export_to_csv(self):
        """Export all database records to CSV file"""
        # Get save location from user
        filename, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Export Weather Records to CSV",
            f"weather_records_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "CSV Files (*.csv);;All Files (*)"
        )
        
        if not filename:
            return  # User cancelled
        
        self.status.setText("Exporting to CSV...")
        QtWidgets.QApplication.processEvents()
        
        success, message = self.db.export_to_csv(filename)
        
        if success:
            self.status.setText(f"Export successful: {message}")
            QtWidgets.QMessageBox.information(self, "Export Successful", 
                f"{message} to:\n{filename}")
        else:
            self.status.setText("Export failed")
            QtWidgets.QMessageBox.critical(self, "Export Failed", 
                f"Could not export data:\n{message}")
    
    def show_pm_accelerator_info(self):
        """Display information about PM Accelerator program"""
        info_text = """
        <h2>About Product Manager Accelerator</h2>
        
        <p>The <b>Product Manager Accelerator Program</b> is designed to support PM professionals through every 
        stage of their careers. From students looking for entry-level jobs to Directors looking to take on a 
        leadership role, our program has helped over hundreds of students fulfill their career aspirations.</p>
        
        <p>Our Product Manager Accelerator community are ambitious and committed. Through our program they have 
        learnt, honed and developed new PM and leadership skills, giving them a strong foundation for their 
        future endeavors.</p>
        
        <h3>Our Services:</h3>
        <p><b>🚀 PMA Pro</b><br/>
        End-to-end product manager job hunting program that helps you master FAANG-level Product Management 
        skills. 25% of offers came from tier 1 companies with salaries as high as $800K/year.</p>
        
        <p><b>🚀 AI PM Bootcamp</b><br/>
        Gain hands-on AI Product Management skills by building a real-life AI product with a team of 
        AI Engineers, data scientists, and designers.</p>
        
        <p><b>🚀 PMA Power Skills</b><br/>
        Designed for existing product managers to sharpen their product management skills, leadership skills, 
        and executive presentation skills.</p>
        
        <p><b>🚀 PMA Leader</b><br/>
        Accelerate your product management career, get promoted to Director and product executive levels, 
        and win in the board room.</p>
        
        <p><b>🚀 1:1 Resume Review</b><br/>
        Get your killer product manager resume rewritten to stand out from the crowd, with an interview guarantee.</p>
        
        <h3>Connect with Us:</h3>
        <p>🌐 Website: <a href="https://www.pmaccelerator.io/">www.pmaccelerator.io</a><br/>
        🔗 LinkedIn: <a href="https://www.linkedin.com/company/product-manager-accelerator/">Product Manager Accelerator</a><br/>
        📺 YouTube: <a href="https://www.youtube.com/c/drnancyli">Dr. Nancy Li</a><br/>
        📱 Instagram: @drnancyli<br/>
        📧 Phone: +1 (954) 889-1063</p>
        
        <p><b>Location:</b> Boston, MA | <b>Founded:</b> 2020<br/>
        <b>Industry:</b> E-Learning Providers</p>
        
        <p style="margin-top: 20px; color: gray; font-size: 10px;">
        This weather application was created by Yahya Chebab as part of the PM Accelerator Technical Assessment.
        </p>
        """
        
        msg = QtWidgets.QMessageBox(self)
        msg.setWindowTitle("About Product Manager Accelerator")
        msg.setTextFormat(QtCore.Qt.RichText)
        msg.setText(info_text)
        msg.setStyleSheet("QLabel{min-width: 550px; max-height: 600px;}")
        
        # Make links clickable
        msg.setTextInteractionFlags(QtCore.Qt.TextBrowserInteraction)
        
        msg.exec_()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    win = WeatherApp()
    win.show()
    sys.exit(app.exec_())
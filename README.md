Advanced Weather App — By Yahya Chebab
A comprehensive desktop weather application built with PyQt5 that provides current weather conditions, forecasts, and complete CRUD operations for weather data storage using SQLite database. Created for the PM Accelerator Technical Assessment.
Features
Weather Operations

🌡️ Current weather conditions (temperature, humidity, wind speed, "feels like")
🌤️ Dynamic weather icons matching current conditions
📅 Date range selection for historical weather queries
🔍 Search by city name, ZIP code, or coordinates
✅ Location validation before data fetching

Database Management (Full CRUD)

CREATE: Fetch and save weather records to SQLite database
READ: View all saved weather records in a table format
UPDATE: Refresh selected records with new weather data
DELETE: Remove records from the database
📊 Export all records to CSV format
📋 Detailed record viewer with complete information

User Interface

Split-panel design: weather query on left, database records on right
Professional styling with grouped sections
Real-time status updates
About section with PM Accelerator program information

Prerequisites

Python 3.6 or higher
OpenWeatherMap API key (free tier available at openweathermap.org)

Installation

Clone or download this repository
Install required dependencies:

bash   pip install PyQt5 requests python-dotenv
```

3. **Set up your API key:**
   - Create a `.env` file in the same directory as the script
   - Add your OpenWeatherMap API key:
```
     API_KEY=your_api_key_here

Replace your_api_key_here with your actual API key

Usage
Run the application:
bashpython advanced_weather_app.py
Fetching and Saving Weather Data

Enter a location using any of these formats:

City name: London, New York, Tokyo
City and country: Paris,FR, Toronto,CA
ZIP code: 10001,US
Coordinates: lat,lon


Select date range using the date pickers

Start Date: Beginning of weather data period
End Date: End of weather data period
Note: Free API tier provides 5-day forecast; historical data requires paid tier


Click "Fetch & Save Weather" to:

Validate the location
Fetch current weather and forecast data
Calculate aggregated statistics (avg, min, max temperatures)
Save the record to the database
Display current weather information



Managing Records
View Records

All saved records appear in the table on the right panel
Click "Refresh Records" to reload the table

View Details

Select a record from the table
Click "View Details" to see complete information including:

Temperature statistics (avg, min, max)
Weather description
Humidity and wind speed
Creation and last update timestamps



Update Records

Select a record from the table (data loads into the form)
Modify location or date range if desired
Click "Update Selected"
Confirm the update
Fresh weather data will be fetched and the record updated

Delete Records

Select a record from the table
Click "Delete Selected"
Confirm deletion (this action cannot be undone)

Export Data

Click "Export to CSV" to save all records
Choose location and filename
CSV includes all record fields with headers

Database Schema
The application uses SQLite with the following schema:
sqlweather_records (
    id                    INTEGER PRIMARY KEY,
    location              TEXT,
    start_date            TEXT,
    end_date              TEXT,
    avg_temp              REAL,
    min_temp              REAL,
    max_temp              REAL,
    weather_description   TEXT,
    humidity              REAL,
    wind_speed            REAL,
    created_at            TEXT,
    updated_at            TEXT
)
```

Database file: `weather_data.db` (automatically created)

## Validation Features

### Location Validation
- Validates location by testing API call before saving
- Displays validated location name
- Prevents invalid locations from being stored

### Date Range Validation
- Start date must be before end date
- End date cannot be in the future
- Maximum range: 365 days
- Clear error messages for validation failures

## About PM Accelerator

This application includes an information section about the Product Manager Accelerator program. Click the **"ℹ️ About PM Accelerator"** button to learn about:
- PMA Pro
- AI PM Bootcamp
- PMA Power Skills
- PMA Leader
- 1:1 Resume Review services

## API Information

This app uses OpenWeatherMap API endpoints:
- **Current Weather Data API**: Real-time weather conditions
- **5-Day / 3-Hour Forecast API**: Future weather predictions

All temperature values are in Celsius, wind speed in meters per second.

## Error Handling

Comprehensive error handling for:
- Missing or invalid API key
- Invalid locations
- Network connectivity issues
- API timeout errors
- Database operation failures
- Invalid date ranges

Errors are displayed via dialog boxes with descriptive messages.

## Dependencies

- **PyQt5**: GUI framework
- **requests**: HTTP library for API calls
- **python-dotenv**: Environment variable management
- **sqlite3**: Database operations (built-in)
- **csv**: CSV export functionality (built-in)
- **datetime**: Date handling (built-in)

## File Structure
```
├── advanced_weather_app.py    # Main application
├── .env                       # API key configuration
├── weather_data.db            # SQLite database (auto-created)
└── README.md                  # This file
Troubleshooting
"API key not found" error:

Ensure .env file exists in the same directory
Verify format: API_KEY=your_actual_key
No quotes or spaces around the key

Location validation fails:

Check spelling of city name
Try including country code: Springfield,US
Verify internet connection

No records appearing:

Click "Refresh Records" button
Check if weather_data.db file exists
Ensure you've saved at least one weather record

Export fails:

Ensure you have write permissions in the selected directory
Check that the file isn't already open in another program

Database errors:

Delete weather_data.db file to reset the database
Application will recreate it on next launch

API Limitations

Free tier: 60 calls/minute, 1,000,000 calls/month
Historical data requires paid subscription
Forecast limited to 5 days on free tier
Rate limiting may occur with rapid requests

License
This project was created as part of the PM Accelerator Technical Assessment and is available for educational use.
Author
Yahya Chebab
Created for Product Manager Accelerator Technical Assessment
Credits

Weather data provided by OpenWeatherMap
Built for Product Manager Accelerator

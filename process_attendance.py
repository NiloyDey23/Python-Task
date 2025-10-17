
import pandas as pd
from datetime import time
import os


input_file = "attendance_logs_1.log"
error_log = "attendance_error_log.txt"

def process_attendance():
    
    # Removing previous error log if exists
    if os.path.exists(error_log):
        os.remove(error_log)
        
    
    try:
        df = pd.read_csv(input_file, sep=r"\s{2,}|\t| ", engine="python", header=None)
    except Exception as e:
        with open(error_log, "w") as f:
            f.write(f"Error reading file '{input_file}': {e}\n")
        raise SystemExit(f"Error reading file: {e}")
    
    df.columns = ["EmpID", "FirstName", "LastName", "Timestamp", "Device1", "Device_type"]
    
    # Validating & Logging Missing Values
    missing_rows = df[df.isnull().any(axis=1)]
    if not missing_rows.empty:
        with open(error_log, "a") as f:
            f.write("Missing values detected in the following rows:\n")
            f.write(missing_rows.to_string(index=False))
            f.write("\n\n")
    
    # Also check for invalid timestamps
    invalid_timestamps = df[~df["Timestamp"].astype(str).str.isnumeric()]
    if not invalid_timestamps.empty:
        with open(error_log, "a") as f:
            f.write("Invalid timestamp values detected:\n")
            f.write(invalid_timestamps.to_string(index=False))
            f.write("\n\n")
    
    # Drop incomplete rows to prevent processing errors
    df = df.dropna()
    
    
    # Reading the log file
    df = pd.read_csv(input_file, sep=r"\s{2,}|\t| ", engine="python", header=None)
    df.columns = ["EmpID", "FirstName", "LastName", "Timestamp", "Device1", "Device_type"]
    
    # Combining first and last name
    df["Name"] = df["FirstName"] + " " + df["LastName"]
    df.drop(["FirstName", "LastName"], axis=1, inplace=True)
    
    # Combining Device Names
    df["Device"] = df["Device1"] + " " + df["Device_type"]
    df.drop(["Device1", "Device_type"], axis=1, inplace=True)
    
    # Converting Unix timestamp → datetime
    df["Datetime"] = pd.to_datetime(df["Timestamp"], unit="s")
    df["Date"] = df["Datetime"].dt.date
    df["Time"] = df["Datetime"].dt.time
    
    # Defining Early and late time
    late_start = time(9, 30)
    early_end = time(17, 00)
    
    # Getting first check-in and last check-out per person per day
    daily_summary = (df.groupby(["EmpID", "Name", "Date"]).agg(First_Punch=("Datetime", "min"), Last_Punch=("Datetime", "max"), 
                                Total_Punches=('EmpID','count')).reset_index())
    
    # Calculating the working hours
    daily_summary["Working_Hours"] = ((daily_summary["Last_Punch"] - daily_summary["First_Punch"]).dt.total_seconds()/ 3600).round(2)
    
    # Determining attendance status
    def get_status(row):
        check_in = row["First_Punch"].time()
        check_out = row["Last_Punch"].time()
        
        if check_in > late_start and check_out < early_end:
            return "Late + Early Leave"
        elif check_in > late_start:
            return "Late Entry"
        elif check_out < early_end:
            return "Early exit"
        else:
            return "Present"
    
    daily_summary["Status"] = daily_summary.apply(get_status, axis=1)
    
    
    # Exporting to CSV and JSON 
    daily_summary.to_csv("attendance_daily_summary.csv", index=False)
    
    daily_summary.to_json("attendance_daily_summary.json", orient="records", date_format="iso")
    
    print("Task is done successfully")
    
    pass


if __name__ == "__main__":
    process_attendance()

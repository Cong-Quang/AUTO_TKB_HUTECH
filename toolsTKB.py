import requests
from datetime import datetime, timedelta
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
import pickle
import os

# -------------------------
# Google Calendar Config
# -------------------------
SCOPES = ["https://www.googleapis.com/auth/calendar"]
CLIENT_ID = "KEY_GOOGLE_CONSOLE"
CLIENT_SECRET = "KEY_GOOGLE_CONSOLE"
CALENDAR_ID = "ID_CALENDAR"

def get_calendar_service():
    creds = None
    if os.path.exists("token.pkl"):
        with open("token.pkl", "rb") as token:
            creds = pickle.load(token)

    if not creds:
        flow = InstalledAppFlow.from_client_config(
            {
                "installed": {
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": ["http://localhost"],
                }
            },
            SCOPES,
        )
        creds = flow.run_local_server(port=0)
        with open("token.pkl", "wb") as token:
            pickle.dump(creds, token)

    return build("calendar", "v3", credentials=creds)

# -------------------------
# Hutech API Config
# -------------------------
url = "https://api.hutech.edu.vn/api-elearning-v2/api/tkb-sinh-vien/xem-tkb"
headers = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "vi",
    "app-key": "MOBILE_HUTECH",
    "authorization": "Bearer YOUR_ACCESS_TOKEN",
    "content-type": "application/json",
    "origin": "https://sinhvien1.hutech.edu.vn",
    "referer": "https://sinhvien1.hutech.edu.vn/",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36",
}

payload = {}

# -------------------------
# Tiết học → Giờ học mapping
# -------------------------
TIET_MAP = {
    1: ("06:45", "07:35"),
    2: ("07:35", "08:25"),
    3: ("08:25", "09:15"),
    4: ("09:20", "10:10"),
    5: ("10:10", "11:00"),
    6: ("11:00", "11:35"),
    7: ("12:30", "13:20"),
    8: ("13:20", "14:10"),
    9: ("14:10", "14:45"),
    10: ("15:05", "15:55"),
    11: ("15:55", "16:45"),
    12: ("16:45", "17:20"),
    13: ("18:00", "18:50"),
    14: ("18:50", "19:40"),
    15: ("19:40", "20:15"),
}

def tiet_to_time(ngay_hoc: str, tiet_bd: int, so_tiet: int):
    start_str, _ = TIET_MAP[tiet_bd]
    _, end_str = TIET_MAP[tiet_bd + so_tiet - 1]

    start_dt = datetime.strptime(f"{ngay_hoc} {start_str}", "%d/%m/%Y %H:%M")
    end_dt = datetime.strptime(f"{ngay_hoc} {end_str}", "%d/%m/%Y %H:%M")

    return start_dt, end_dt

# -------------------------
# Main
# -------------------------
def main():
    response = requests.post(url, headers=headers, json=payload)

    if response.status_code != 201:
        print("❌ API Error:", response.status_code, response.text)
        return

    data = response.json()
    today = datetime.today().date()
    service = get_calendar_service()

    for mon in data:
        for tkb in mon.get("chi_tiet_tkb", []):
            ngay_hoc = datetime.strptime(tkb["ngay_hoc"], "%d/%m/%Y").date()
            if ngay_hoc >= today:
                # Convert tiết học sang giờ
                start_dt, end_dt = tiet_to_time(
                    tkb["ngay_hoc"], int(tkb["tiet_bd"]), int(tkb["so_tiet"])
                )

                # Tạo sự kiện
                event = {
                    "summary": mon["ten_hp"],
                    "location": tkb["phong_hoc"],
                    "description": f"Mã HP: {mon['ma_hp']}",
                    "start": {"dateTime": start_dt.isoformat(), "timeZone": "Asia/Ho_Chi_Minh"},
                    "end": {"dateTime": end_dt.isoformat(), "timeZone": "Asia/Ho_Chi_Minh"},
                }

                created_event = service.events().insert(
                    calendarId=CALENDAR_ID, body=event
                ).execute()

                print(f"Đã thêm: {mon['ten_hp']} | {created_event.get('htmlLink')}")

if __name__ == "__main__":
    main()

from datetime import datetime, date, timedelta
from collections import defaultdict
import os
import requests
from icalendar import Calendar, Event
import zoneinfo

ICS_URL = os.environ.get("UNI_ICS_URL")
LOCAL_TZ = zoneinfo.ZoneInfo("Europe/Vienna")

def download_and_process_ics(url):
    if not url:
        raise ValueError("Keine Uni-ICS-URL gefunden!")
    
    if url.startswith("webcal://"):
        url = "https://" + url[9:]
    
    response = requests.get(url)
    response.raise_for_status()
    
    cal_in = Calendar.from_ical(response.content)
    days_events = defaultdict(list)
    
    for component in cal_in.walk():
        if component.name == "VEVENT":
            dtstart = component.get('dtstart')
            if not dtstart:
                continue
            
            start_dt = dtstart.dt
            if not isinstance(start_dt, datetime):
                continue
            
            # Zeitzone des Feeds in die lokale Wiener Zeit (inkl. Sommer-/Winterzeit) umwandeln
            if start_dt.tzinfo is not None:
                start_dt = start_dt.astimezone(LOCAL_TZ)
            else:
                # Falls der Feed keine Zeitzone mitliefert, interpretieren wir sie als lokal
                start_dt = start_dt.replace(tzinfo=LOCAL_TZ)
                
            event_date = start_dt.date()
            start_time_str = start_dt.strftime("%H:%M")
            
            dtend = component.get('dtend')
            end_dt = dtend.dt if dtend else start_dt
            if not isinstance(end_dt, datetime):
                end_dt = start_dt
                
            if end_dt.tzinfo is not None:
                end_dt = end_dt.astimezone(LOCAL_TZ)
            else:
                end_dt = end_dt.replace(tzinfo=LOCAL_TZ)
                
            end_time_str = end_dt.strftime("%H:%M")
            
            summary = str(component.get('summary', 'Kein Titel'))
            location = str(component.get('location', ''))
            description = str(component.get('description', ''))
            
            days_events[event_date].append({
                'start_dt': start_dt,
                'end_dt': end_dt,
                'start': start_time_str,
                'end': end_time_str,
                'title': summary,
                'location': location,
                'description': description
            })

    cal_out = Calendar()
    cal_out.add('prodid', '-//Uni Kalender Komprimierer//DE')
    cal_out.add('version', '2.0')
    
    for ev_date, events in sorted(days_events.items()):
        events = sorted(events, key=lambda x: x['start_dt'])
        
        day_start_dt = events[0]['start_dt']
        day_end_dt = max(e['end_dt'] for e in events)
        
        if day_start_dt == day_end_dt:
            day_end_dt = day_start_dt + timedelta(hours=1)
        
        event_count = len(events)
        titles = ", ".join(dict.fromkeys(e['title'] for e in events))
        if len(titles) > 60:
            titles = titles[:57] + "..."
        
        summary = f"Uni-Tag: {event_count} Termin(e) ({titles})"
        
        desc_lines = []
        for e in events:
            # 1. Uhrzeit mit "Uhr" dahinter
            time_str = f"• {e['start']} - {e['end']} Uhr"
            desc_lines.append(time_str)
            
            # 2. Titel
            desc_lines.append(e['title'])
            
            # 3. Ort
            if e['location']:
                desc_lines.append(e['location'])
            
            # 4. Info/Beschreibung
            if e['description'].strip():
                cleaned_desc = e['description'].strip()
                desc_lines.append(f"  ↳ Info: {cleaned_desc}")
            
            desc_lines.append("")
            
        full_description = "\n".join(desc_lines)
        
        event = Event()
        event.add('summary', summary)
        event.add('dtstart', day_start_dt)
        event.add('dtend', day_end_dt)
        event.add('description', full_description)
        
        cal_out.add_component(event)
        
    with open('compressed_uni.ics', 'wb') as f:
        f.write(cal_out.to_ical())

if __name__ == "__main__":
    download_and_process_ics(ICS_URL)

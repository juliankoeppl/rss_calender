from datetime import datetime, date, timedelta
from collections import defaultdict
import os
import requests
from icalendar import Calendar, Event

ICS_URL = os.environ.get("UNI_ICS_URL")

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
            # Wir ignorieren rein ganztägige Einzeltermine im Original-Feed
            if not isinstance(start_dt, datetime):
                continue
                
            event_date = start_dt.date()
            
            # 1 Stunde auf die Startzeit addieren, falls der Feed um 1 Std. versetzt ist
            start_dt_fixed = start_dt + timedelta(hours=1)
            start_time_str = start_dt_fixed.strftime("%H:%M")
            
            dtend = component.get('dtend')
            end_dt = dtend.dt if dtend else start_dt
            if not isinstance(end_dt, datetime):
                end_dt = start_dt
                
            # Auch auf die Endzeit 1 Stunde addieren
            end_dt_fixed = end_dt + timedelta(hours=1)
            end_time_str = end_dt_fixed.strftime("%H:%M")
            
            # Variablen sauber auslesen
            summary = str(component.get('summary', 'Kein Titel'))
            location = str(component.get('location', ''))
            description = str(component.get('description', ''))
            
            days_events[event_date].append({
                'start_dt': start_dt_fixed,
                'end_dt': end_dt_fixed,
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
        # Termine nach Startzeit sortieren
        events = sorted(events, key=lambda x: x['start_dt'])
        
        # Frühester Start und spätester Endzeitpunkt des Tages
        day_start_dt = events[0]['start_dt']
        day_end_dt = max(e['end_dt'] for e in events)
        
        # Falls Start- und Endzeit identisch sind, geben wir dem Block standardmäßig 1 Stunde Dauer
        if day_start_dt == day_end_dt:
            day_end_dt = day_start_dt + timedelta(hours=1)
        
        event_count = len(events)
        titles = ", ".join(dict.fromkeys(e['title'] for e in events))
        if len(titles) > 60:
            titles = titles[:57] + "..."
        
        summary = f"Uni-Tag: {event_count} Termin(e) ({titles})"
        
        # Notizen für den Tag zusammenbauen in deinem gewünschten Format
        desc_lines = []
        for e in events:
            # Zeile 1: Uhrzeit mit "Uhr" dahinter
            time_str = f"• {e['start']} - {e['end']} Uhr"
            desc_lines.append(time_str)
            
            # Zeile 2 & 3: Titel und Ort
            desc_lines.append(e['title'])
            if e['location']:
                desc_lines.append(e['location'])
            
            # Zeile 4: Original-Info/Notiz (falls vorhanden)
            if e['description'].strip():
                cleaned_desc = e['description'].strip()
                desc_lines.append(f"  ↳ Info: {cleaned_desc}")
            
            desc_lines.append("") # Leerzeile zwischen den Terminen
            
        full_description = "\n".join(desc_lines)
        
        # Event mit exakter Start- und Endzeit des Tages erstellen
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
```[cite: 3]

Kopiere diesen Code komplett in deine `process_calendar.py` auf GitHub, speichere ihn ab und starte den Workflow neu[cite: 3].

<FollowUp label="Soll ich dir zeigen, wie du den Workflow auf GitHub neu startest?" query="Ja, zeige mir bitte, wie ich den Workflow auf GitHub manuell starte."/>

from datetime import datetime, date, timedelta
from collections import defaultdict
import os
import requests
from icalendar import Calendar, Event

# Die URL wird sicher aus den GitHub Secrets geladen
ICS_URL = os.environ.get("https://online.mdw.ac.at/mdw_onlinej/ws/termin/ical?pStud=618F63759C329D65&pToken=4B54EF4A213C6C9DAB1E713A1F6710C48F05919466FA617DA941B83CBECD1645")

def download_and_process_ics(url):
    if not url:
        raise ValueError("Keine Uni-ICS-URL gefunden!")
    
    # webcal:// in https:// umwandeln, falls nötig
    if url.startswith("webcal://"):
        url = "https://" + url[9:]
    
    response = requests.get(url)
    response.raise_for_status()
    
    cal_in = Calendar.from_ical(response.content)
    days_events = defaultdict(list)
    
    # Alle Termine durchgehen und nach Datum gruppieren
    for component in cal_in.walk():
        if component.name == "VEVENT":
            dtstart = component.get('dtstart')
            if not dtstart:
                continue
            
            start_dt = dtstart.dt
            if isinstance(start_dt, datetime):
                event_date = start_dt.date()
                start_time_str = start_dt.strftime("%H:%M")
            else:
                event_date = start_dt
                start_time_str = "Ganztägig"
            
            dtend = component.get('dtend')
            end_time_str = ""
            if dtend and isinstance(dtend.dt, datetime):
                end_time_str = dtend.dt.strftime("%H:%M")
            
            summary = str(component.get('summary', 'Kein Titel'))
            location = str(component.get('location', ''))
            
            days_events[event_date].append({
                'start': start_time_str,
                'end': end_time_str,
                'title': summary,
                'location': location
            })

    # Neuen, komprimierten Kalender erstellen
    cal_out = Calendar()
    cal_out.add('prodid', '-//Uni Kalender Komprimierer//DE')
    cal_out.add('version', '2.0')
    
    for ev_date, events in sorted(days_events.items()):
        # Termine des Tages nach Startzeit sortieren
        events = sorted(events, key=lambda x: x['start'])
        
        event_count = len(events)
        titles = ", ".join(dict.fromkeys(e['title'] for e in events)) # Duplikate im Titel vermeiden
        if len(titles) > 60:
            titles = titles[:57] + "..."
        
        summary = f"Uni-Tag: {event_count} Termin(e) ({titles})"
        
        # Notizen (Beschreibung) für den Tag zusammenbauen
        desc_lines = ["Übersicht der heutigen Uni-Termine:\n"]
        for e in events:
            time_str = f"{e['start']}"
            if e['end']:
                time_str += f" - {e['end']}"
            line = f"• {time_str}: {e['title']}"
            if e['location']:
                line += f" (Ort: {e['location']})"
            desc_lines.append(line)
        
        full_description = "\n".join(desc_lines)
        
        # Ganztägiges Event für den Tag anlegen, das alle Details im Text trägt
        event = Event()
        event.add('summary', summary)
        event.add('dtstart', ev_date)
        event.add('dtend', ev_date + timedelta(days=1)) # iCal Ganztages-Enddatum ist der Folgetag
        event.add('description', full_description)
        
        cal_out.add_component(event)
        
    # Neue ICS-Datei speichern
    with open('compressed_uni.ics', 'wb') as f:
        f.write(cal_out.to_ical())

if __name__ == "__main__":
    download_and_process_ics(ICS_URL)

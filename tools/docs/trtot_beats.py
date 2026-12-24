# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T's ready-made beats (docs/mt/TRTOT_PLAN.md section 6), each checked against the pages in SOURCES
(2026-12-18; the URLs are in the plan). Steps: X 100, x 70, g 40, - none; lane names are the Kit page's.
The firmware's flash table and the model are generated from this file."""

from pathlib import Path

P = {
'House 1':(16,{'KD':'X---X---X---X---','CP':'----X-------X---','OH':'--x---x---x---x-'}),
'House 2':(16,{'KD':'X---X---X---X---','CP':'----X-------X---','CH':'x-x-x-xxx-x-x-x-','OH':'--x---x---x---x-','SN':'---------------x'}),
'House 3':(32,{'KD':'X---X---X---X---X---X---X---X---','CP':'----X-------X-------X-------X---','OH':'--x---x---x---x---x---x---x---x-','CH':'x-g-x--gxg--x--gxg--x--gxg--x--g'}),
'Jackin':(32,{'KD':'X---X---X---X---X---X---X---X---','SN':'x---x---x-------x---x---x-------','CP':'-X--X---X---X-----X-X---X-X-----','OH':'--x---x---x---x---x---x---x---x-','SH':'----------x---X-----------x---X-'}),
'Minimal':(32,{'KD':'X---X---X---X---X---X---X---X---','CP':'----X-------X-------X-------X---','SN':'----x-------x-------x-------x---','CH':'--x---x---x---x---x---x---x---x-','SH':'-----x--------xx-----x--------xx'}),
'Tech hse':(16,{'KD':'X---X---X---X---','CP':'----X-------X---','SN':'-------g--------','CH':'--x---x---x---x-','RD':'x---x---x---x---'}),
'Detroit':(16,{'KD':'X---X---X---X---','SN':'----X------XX--X','RS':'--xx--x--x-x--xx','CH':'X--xXx--Xx--X--x','OH':'--x---x---x---x-'}),
'Techno':(32,{'KD':'X---X---X---X---X---X---X---X---','SN':'--x---x----x-x-x--x---x----x-x-x','CH':'xxXxxxXxxxXxxxXxxxXxxxXxxxXxxxXx','RD':'x---x---x---x---x---x---x---x---','LT':'--------------x---------------x-','SH':'x-x-------------x-x-------------'}),
'Disco':(32,{'KD':'X---X---X---X---X---X---X---X---','SN':'----X-------X-------X------gX---','CH':'X-xgX-xgX-xgX-xgX-xgX-xgX-xgX-xg','OH':'--------------x-----------------','SH':'----x-------x-------x-------x---'}),
'Boom bap':(16,{'KD':'X-x---X---X-----','SN':'----X-------X---','CH':'x-x-x-xxx-x-x-x-'}),
'Hip hop':(32,{'KD':'X--x------X-----X--x------X-----','SN':'----X-------X-------X-------X--x','CH':'x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-'}),
'W. Coast':(32,{'KD':'X-----X-X-------X-X---X-X-------','CP':'----X-------X-------X-------X---','OH':'x---x-x-x---x---x-x-x---x---x---','CH':'--x-------x---x-------x---x---x-','SH':'----x-------x-------x-------x---'}),
'Trap 1':(32,{'KD':'X-------------X---X-------------','CP':'--------X---------------X-------','CH':'x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-'}),
'Trap 2':(32,{'KD':'X-----------X-------X-----------','CP':'--------X---------------X-------','SN':'----------------------------X-X-','CH':'x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-'}),
'UK drill':(32,{'KD':'X-------------------X-X-X-------','SN':'--------X---------X---------X---','CH':'x--x--x-x--xx-x-x--x--x-x--x--x-','SH':'x--x--xxx--x--x-xx-x--x-x--x--x-','OH':'--x-----x---------x-------------'}),
'Miami':(32,{'KD':'X-----X---------X-----X---X--X--','SN':'----X-------X-------X-------X---','CP':'----X-------X-------X-------X---','CH':'x-xxx-xxx-xxx-xxx-xxx-xxx-xx--xx','OH':'-x--------------------------x---','SH':'x-x---x-x-x---x-x-x---x-x-xx--x-'}),
'Amen':(64,{'KD':'X-X-------xX----X-X-------xX----X-X-------X-------XX------X-----','SN':'----X--x-x--X--x----X--x-x--X--x----X--x-x----X--x--X--x-x----X-','RD':'X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X---X-X-','CY':'----------------------------------------------------------X-----'}),
'DnB':(16,{'KD':'X---------X-----','SN':'----X-------X---','CH':'x-x-x-xxxxx-x-x-'}),
'Raw DnB':(16,{'KD':'X---------X-----','SN':'----X-------X---','CH':'x-x-x-x-x-xgxgx-','RD':'x-x-x-x-x-x-x-x-'}),
'Neuro':(16,{'KD':'X------X--------','SN':'----X-------X---'}),
'DnB half':(16,{'KD':'X---------X-----','SN':'--------X-------'}),
'UKG':(32,{'KD':'X---------X-----X-X-------X-----','RS':'----X--g----X-------X--ggg--X---','CH':'--x---x---x---x---x---x---x---x-','SH':'--x---x---x---x---x---x---x---x-','CY':'X-------------------------------'}),
'2-step':(16,{'KD':'X---------X-----','RS':'----X-------X---','OH':'--x---x---x---x-'}),
'2-step 2':(32,{'KD':'X----------X--X---------X--X--X-','SN':'----X-------X-------X-------X---','CH':'--x---x---x---x---x---x---x---x-','SH':'-g----xg-g-------gx---x--gxg----'}),
'Electro':(32,{'KD':'X-----X---X-----X-----X---X-----','SN':'----X-------X-------X-------X--X','CH':'XxXxXxXxXxXxXxXxXxXxXxXxXxXxXxXx','RS':'---------------------------x-x--'}),
'UK broken':(32,{'KD':'X---------X-----X---------X-----','RS':'----X--x----X-------X--x--------','SN':'-------------------------------x'}),
'Rock 1':(16,{'KD':'X-------X-------','SN':'----X-------X---','CH':'x-x-x-x-x-x-x-x-'}),
'Rock 2':(16,{'KD':'X-------Xx------','SN':'----X-------X---','CH':'x-x-x-x-x-x-x-x-'}),
'Funk':(16,{'KD':'X-X-------X-----','SN':'----X--g-g--X---','CH':'x-x-x-xxxxx-x---','OH':'--------------x-'}),
'Half-time':(16,{'KD':'X---------------','SN':'--------X-------','CH':'x---x---x---x---'}),
'Bossa':(32,{'KD':'X-----x-X-----x-X-----x-X-----x-','RS':'X-----X-----X-------X-----X-----','CH':'x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-'}),
'Reggaeton':(16,{'KD':'X---X---X---X---','SN':'---X--X--x-X--X-','CP':'---X------------','CH':'x---x---x---x---','SH':'ggxxggxxggxxggxx'}),
'Son 3-2':(16,{'RS':'X--X--X---X-X---'}),
'Rumba':(16,{'RS':'X--X---X--X-X---'}),
}

GROUPS = {1: ['House 1', 'House 2', 'House 3', 'Jackin', 'Minimal', 'Tech hse', 'Detroit', 'Techno', 'Disco'], 2: ['Boom bap', 'Hip hop', 'W. Coast', 'Trap 1', 'Trap 2', 'UK drill', 'Miami'], 3: ['Amen', 'DnB', 'Raw DnB', 'Neuro', 'DnB half', 'UKG', '2-step', '2-step 2', 'Electro', 'UK broken'], 4: ['Rock 1', 'Rock 2', 'Funk', 'Half-time', 'Bossa', 'Reggaeton', 'Son 3-2', 'Rumba']}

SOURCES = {
    'House 1': 'MusicRadar, 6 four-to-the-floor grooves (step 1); Ableton Learning Music, Rock and house',
    'House 2': 'Native Instruments, 7 drum patterns every producer should know (House)',
    'House 3': 'MusicRadar, Beat Building: classic house',
    'Jackin': "Attack Magazine, Beat Dissected, Jackin' House (the kick's ghost hits left out)",
    'Minimal': 'Attack Magazine, Beat Dissected, Minimal House (Perc 3-5 as SH; Perc 1-2 left out)',
    'Tech hse': 'Attack Magazine, Beat Dissected, Chugging Tech House',
    'Detroit': 'Attack Magazine, Beat Dissected, Motor City Detroit Techno',
    'Techno': 'Attack Magazine, Beat Dissected, Thumping Techno',
    'Disco': 'Attack Magazine, Beat Dissected, Loose Disco; Wikipedia, Disco',
    'Boom bap': 'Native Instruments, What is boom bap?',
    'Hip hop': 'Native Instruments, 7 drum patterns every producer should know (Hip-hop)',
    'W. Coast': 'Attack Magazine, Beat Dissected, West Coast Hip-Hop (triangles, vibraslap left out)',
    'Trap 1': 'Native Instruments, How to make a trap beat (32nd rolls left out)',
    'Trap 2': 'Native Instruments, 7 drum patterns every producer should know (Trap; 32nd rolls left out)',
    'UK drill': 'Attack Magazine, Beat Dissected, UK Drill, bars 1-2 (rolls, velocities left out; lower confidence)',
    'Miami': 'Attack Magazine, Beat Dissected, Miami Bass',
    'Amen': 'Elephant Drums, The famous Amen Break drum groove; Ethan Hein, Building the Amen break; velocities: MusicRadar, Amen-style break',
    'DnB': "Native Instruments, 7 drum patterns every producer should know (Drum 'n' Bass); MusicRadar, 6 jungle and DnB grooves (step 2)",
    'Raw DnB': 'Attack Magazine, Beat Dissected, Raw Drum & Bass',
    'Neuro': 'MusicRadar, 6 jungle and DnB grooves (step 5; no hats given)',
    'DnB half': 'MusicRadar, 6 jungle and DnB grooves (step 4)',
    'UKG': 'Attack Magazine, Beat Dissected, UK Garage (loose rims put on the nearest step)',
    '2-step': 'Attack Magazine, Beat Dissected, Create Syncopated 2-Step Grooves Like A Pirate; Wikipedia, 2-step garage',
    '2-step 2': 'Attack Magazine, Beat Dissected, Rolling 2-Step Garage (tambourine 16ths, 808 layer left out)',
    'Electro': 'MusicRadar, Beat Building: old school electro',
    'UK broken': "MusicRadar, Beat Building: broken UK techno (the last snare's step is ours)",
    'Rock 1': 'Ableton Learning Music, Rock and house; Wikipedia, Backbeat',
    'Rock 2': 'Native Instruments, 7 drum patterns every producer should know (Rock)',
    'Funk': 'Native Instruments, 7 drum patterns every producer should know (Funk)',
    'Half-time': 'Wikipedia, Half-time (music)',
    'Bossa': 'Brit + Co, bossa nova groove on the drum set; MusicRadar, bossa nova beats; Wikipedia, Clave (rhythm)',
    'Reggaeton': 'MusicRadar, Beat Building: reggaeton; Native Instruments, reggaeton',
    'Son 3-2': 'Wikipedia, Clave (rhythm)',
    'Rumba': 'Wikipedia, Clave (rhythm)',
}

NAMES = ["KD", "SN", "CP", "RS", "CH", "OH", "LT", "MT", "HT", "CY", "RD", "CB", "SH", "PC"]  # trtot.h's Name
INC = Path(__file__).resolve().parents[2] / "core" / "mods" / "trtot_beats.inc"


def write_inc() -> None:
    """core/mods/trtot_beats.inc: the firmware's flash table (trtot.cpp's kBeatTable)."""
    lines = ["// Modular-Trackular mods. SPDX-License-Identifier: MIT",
             "// Written by tools/docs/trtot_beats.py: TR T0T's ready-made beats. Don't edit by hand.", "",
             "const Beat kBeatTable[] = {"]
    for name, (length, lanes) in P.items():
        cells = ", ".join(f'{{ {NAMES.index(k)}, "{v}" }}' for k, v in lanes.items())
        lines.append(f'    {{ "{name}", {length}, {len(lanes)}, {{ {cells} }} }},')
    lines.append("};")
    INC.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    for name, (length, lanes) in P.items():
        assert len(name) <= 9 and all(len(v) == length and not set(v) - set("Xxg-") for v in lanes.values()), name
        assert len(lanes) <= 6 and set(lanes) <= set(NAMES), name
    write_inc()
    print(len(P), "beats ok, written to", INC.name)

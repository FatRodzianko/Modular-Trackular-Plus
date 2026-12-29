# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T's ready-made beats (docs/mt/TRTOT_PLAN.md section 6), each checked against the pages in SOURCES
(2026-12-18, LANDR's 2026-12-28; the URLs are in the plan). Steps: X 100, x 70, g 40, - none; lane names are the
Kit page's. FX has the hits that play a Roll or start late. The firmware's flash table and the model are generated
from this file."""

from pathlib import Path

P = {
'House 1':(16,{'KD':'X---X---X---X---','CP':'----X-------X---','OH':'--x---x---x---x-'}),
'House 2':(16,{'KD':'X---X---X---X---','CP':'----X-------X---','CH':'x-x-x-xxx-x-x-x-','OH':'--x---x---x---x-','SN':'---------------x'}),
'House 3':(32,{'KD':'X---X---X---X---X---X---X---X---','CP':'----X-------X-------X-------X---','OH':'--x---x---x---x---x---x---x---x-','CH':'x-g-x--gxg--x--gxg--x--gxg--x--g'}),
'90s house':(16,{'KD':'X---x---X---x---','CP':'----X-------X---','OH':'--x---x---x---x-','RD':'x-x-x-x-x-xx-x-g','LT':'---X--x-------X-','MT':'---------x---X-X','HT':'----------X-----'}),
'Jackin':(32,{'KD':'X---X---X---X---X---X---X---X---','SN':'x---x---x-------x---x---x-------','CP':'-X--X---X---X-----X-X---X-X-----','OH':'--x---x---x---x---x---x---x---x-','SH':'----------x---X-----------x---X-'}),
'Deep hse':(64,{'KD':'X---X---X---X---X---X---X---X---X---X---X---X---X---X---X---X---','SN':'----X-------Xx-----xX-xx----X--X----X-------Xx-----xX-xx----X-XX','CH':'---x-gx--gxxggx---gx-gx--gxx-gx---gx-gx--gxxggx---gx-gx--gxx-gx-','RD':'--x---x---x---x---x---x---x---x---x---x---x---x---x---x---x---x-'}),
'Disco':(32,{'KD':'X---X---X---X---X---X---X---X---','SN':'----X-------X-------X------gX---','CH':'X-xgX-xgX-xgX-xgX-xgX-xgX-xgX-xg','OH':'--------------x-----------------','SH':'----x-------x-------x-------x---'}),
'Tech hse':(16,{'KD':'X---X---X---X---','CP':'----X-------X---','SN':'-------g--------','CH':'--x---x---x---x-','RD':'x---x---x---x---'}),
'Tech hse2':(16,{'KD':'X---X---X---X---','SN':'----X-------X--X','CH':'--x--gx---x---x-','RD':'---------xxx--x-'}),
'Minimal':(32,{'KD':'X---X---X---X---X---X---X---X---','CP':'----X-------X-------X-------X---','SN':'----x-------x-------x-------x---','CH':'--x---x---x---x---x---x---x---x-','SH':'-----x--------xx-----x--------xx'}),
'Minimal 2':(16,{'KD':'X---X---X---X-X-','CH':'--x-------------','RD':'-----------x--x-','HT':'--------------x-','MT':'---------------x'}),
'Detroit':(16,{'KD':'X---X---X---X---','SN':'----X------XX--X','RS':'--xx--x--x-x--xx','CH':'X--xXx--Xx--X--x','OH':'--x---x---x---x-'}),
'Thumping':(32,{'KD':'X---X---X---X---X---X---X---X---','SN':'--x---x----x-x-x--x---x----x-x-x','CH':'xxXxxxXxxxXxxxXxxxXxxxXxxxXxxxXx','RD':'x---x---x---x---x---x---x---x---','LT':'--------------x---------------x-','SH':'x-x-------------x-x-------------'}),
'Techno 1':(32,{'KD':'X---X---X---X---X---X---X---X---','CP':'------------X---------------X---','OH':'x-xx--xx--x-------xx--xx--x--xxx'}),
'Techno 2':(16,{'KD':'X---X---X---X---','SN':'----X-------X---','CP':'------------X---','RS':'--x------------x','CH':'gxgggxXggxXggxXg','OH':'--x---x---x---x-','RD':'g-x-g-x-g-x-g-x-','MT':'-----X----------'}),
'Techno 3':(16,{'KD':'X---X---X---X---','SN':'---X------X-----','CP':'---X--X-----X---','RS':'-x----x--------x','CH':'xxgxxgxxgxxgxxgx','RD':'x-x-x-x-x-x-x-x-','LT':'------X-------X-','MT':'------------X---'}),
'Techno 4':(16,{'KD':'X---X---X---X---','SN':'------------X---','CP':'------------X---','OH':'--x---x---x---x-','LT':'XxXXxX----------','MT':'-------X-XX-----'}),
'Techno 5':(16,{'KD':'X---X---X---X---','SN':'----X-------X---','CP':'X---X---X---X---','CH':'xx--x---xx--x---','OH':'--x---x---x---x-','RD':'X-x-X-x-X-x-X-x-','MT':'--------------XX'}),
'Techno 6':(16,{'KD':'X---X---X---X---','SN':'------------X---','CP':'--X---------X---','SH':'xxXxxXxxXxxXxxXX'}),
'Dub tech':(32,{'KD':'X---X---X---X---X---X---X---X---','CP':'----X-------X-------X-------X---','OH':'--x---x---x---x---x---x-------xx','LT':'---X----X-----XX---X----X-X----X'}),
'Rumble':(16,{'KD':'Xgg-Xgg-Xgg-Xgg-','OH':'--x---x---x---x-'}),
'Glitchy':(64,{'KD':'XggXXggXXggXXggXXggXXggXXggXXggXXggXXggXXggXXggXXggXXggXXggXXggX','SN':'----X-------X-------X-------X-------X-------X-------X-------X---','CP':'--------------------------X-xX-X--------------------------X-xX-X','OH':'--x---x---x---x---x---x---x---x---x---x---x---x---x---x---x---x-','LT':'-------------XXX-------------XXX-------------XXX-------------XXX'}),
'Trance':(16,{'KD':'X---X---X---X---','SN':'----X-------X---','CH':'Xxxx-xxxXxxx-xxx','OH':'----x-------x---','RD':'--x---x---x---x-','MT':'----X----X-X--X-'}),
'Eurodance':(16,{'KD':'X---X---X---X---','CP':'----X-------X---','RS':'xgxgxgxgxgxgxgxg','CH':'xx-xxx-xxx-xxx-x','OH':'--x---x---x---x-'}),
'Synthwave':(32,{'KD':'X---X---X---X---X---X---X---X---','SN':'----X-------X-------X-----X-X-X-','CH':'x-x-x-x-x-x-x-x-x-x-x-x-x-------','LT':'--------------------------X-X-X-','RS':'--------------------------x---x-'}),
'Boom bap':(16,{'KD':'X-x---X---X-----','SN':'----X-------X---','CH':'x-x-x-xxx-x-x-x-'}),
'Boom bap2':(64,{'KD':'X--X------------XX-X------X---X-X--X------------Xx-x------X---X-','SN':'----X-------X-------X-------X-------X-------X-------X-------X---','CH':'x-g-x-g-x-g-x---x-g-x-g-x-x-x---x-g-x-g-x-g-x---x-g-x-g-x-x-x---','OH':'--------------x---------------x---------------x---------------x-'}),
'Hip hop':(32,{'KD':'X--x------X-----X--x------X-----','SN':'----X-------X-------X-------X--x','CH':'x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-'}),
'W. Coast':(32,{'KD':'X-----X-X-------X-X---X-X-------','CP':'----X-------X-------X-------X---','OH':'x---x-x-x---x---x-x-x---x---x---','CH':'--x-------x---x-------x---x---x-','SH':'----x-------x-------x-------x---'}),
'Drunk':(64,{'KD':'X-----X---X-----X-X---X---------X-----X---------X-X---X---------','SN':'---X-------X-------X-------X-------X--------X-------X-------X---','CH':'x-x-x-x-x-g-x---x-x-x-g-x-g-x---x-g-x-g-x-g-x---x-x-x-g-x-g-x---','OH':'--------------x---------------x---------------x---------------x-'}),
'Funk hats':(64,{'KD':'X--X---X-xX--X-xX--X---X-xX--X-xX-X----X-xX--X-xX--X---X-xX--X-x','SN':'----X-------X-------X-------X-------X-------X-------X-------X---','CH':'xgxgxgxgxgxgxgxgxxxgxgxgxgxgxgxgxgxgxgxgxgxgxgxgxgxgxgxgxgxgxgxg'}),
'Trap 1':(32,{'KD':'X-------------X---X-------------','CP':'--------X---------------X-------','CH':'x-x-x-x-x-x-x-x-x-x-x-x-x-x-xxxx'}),
'Trap 2':(32,{'KD':'X-----------X-------X-----------','CP':'--------X---------------X-------','SN':'----------------------------X-X-','CH':'x-x-x-xxx-x-x-x-x-x-x-xxx-x-x-x-'}),
'Trap 3':(128,{'KD':'X-----X-----X-----X-X-------X---X-----X---x-X-----x-X-------X---X-----X-----X-------X-------X---X-----X-----X-------X-------x---','SN':'--------X---------------X---------------X---------------X---------------X---------X-----X---------------X---------X-----X-------','CH':'x-g-x-g-x-g-x-g-x-x-g-g-x-ggxgggx-g-x-g-x-g-x-g-x-g-x-g-x-ggg-ggx-x-x-g-x-g-x-g-x-x-g-g-x-ggxgxgx-g-x-g-x-g-x-g-x-g-x-g-x-ggg-gg'}),
'Trap 4':(64,{'KD':'X-----X-----X-------X-------X---X-----X-----X---X-----X-----X---','SN':'--------X---------------X---------------X---------------X-------','OH':'----x-------x-------x-------x-------x-------x-------x-------x---','CH':'xxx---x-x-x--xx-x-x---x-xxx--xx-x-x---x-x-x--xx-xxx---x-xxx--xx-'}),
'UK drill':(32,{'KD':'X-------------------X-X-X-------','SN':'--------X---------X---------X---','CH':'x--x--x-x--xxgxgx--x--x-x--x--x-','SH':'x--x--xxx--x--x-xx-x--x-x--x--x-','OH':'--x--x------------x-------------'}),
'Miami':(32,{'KD':'X-----X---------X-----X---X--X--','SN':'----X-------X-------X-------X---','CP':'----X-------X-------X-------X---','CH':'x-xxx-xxx-xxx-xxx-xxx-xxx-xx--xx','OH':'-x--------------------------x---','SH':'x-x---x-x-x---x-x-x---x-x-xx--x-'}),
'Electro':(32,{'KD':'X-----X---X-----X-----X---X-----','SN':'----X-------X-------X-------X--X','CH':'XxXxXxXxXxXxXxXxXxXxXxXxXxXxXxXx','RS':'---------------------------x-x--'}),
'UK broken':(32,{'KD':'X---------X-----X---------X-----','RS':'----X--x----X-------X--x--------','SN':'-------------------------------x'}),
'UKG':(32,{'KD':'X---------X-----X-X-------X-----','RS':'----X--g----X-------X--ggg--X---','CH':'--x---x---x---x---x---x---x---x-','SH':'--x---x---x---x---x---x---x---x-','CY':'X-------------------------------'}),
'2-step':(16,{'KD':'X---------X-----','RS':'----X-------X---','OH':'--x---x---x---x-'}),
'2-step 2':(32,{'KD':'X----------X--X---------X--X--X-','SN':'----X-------X-------X-------X---','CH':'--x---x---x---x---x---x---x---x-','SH':'-g----xg-g-------gx---x--gxg----'}),
'Dubstep':(128,{'KD':'X-----X-----X-----x-X-------X---X-----X-----X-----x-X-------X---X-----X-----X-----x-X-------X---X-----X-----X-----x-X-----x-X-X-','SN':'--------X---------------X---------------X---------------X---------------X---------------X---------------X---------------X-------','CH':'----x---x---x---x---x---x-gxxxxgx---x---x---x---x---x---x-gxx-ggx---x---x---x---x---x---x-xxxgxxx---x---x---x---x---x---x---x---','CY':'X-------------------------------------------------------------------------------------------------------------------------------'}),
'DnB half':(16,{'KD':'X---------X-----','SN':'--------X-------'}),
'DnB':(16,{'KD':'X---------X-----','SN':'----X-------X---','CH':'x-x-x-xxxxx-x-x-'}),
'Raw DnB':(16,{'KD':'X---------X-----','SN':'----X-------X---','CH':'x-x-x-x-x-xgxgx-','RD':'x-x-x-x-x-x-x-x-'}),
'Neuro':(16,{'KD':'X------X--------','SN':'----X-------X---'}),
'Amen':(64,{'KD':'X-X-------xX----X-X-------xX----X-X-------X-------XX------X-----','SN':'----X--x-x--X--x----X--x-x--X--x----X--x-x----X--x--X--x-x----X-','RD':'X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X-X---X-X-','CY':'----------------------------------------------------------X-----'}),
'Rock 1':(16,{'KD':'X-------X-------','SN':'----X-------X---','CH':'x-x-x-x-x-x-x-x-'}),
'Rock 2':(16,{'KD':'X-X-----X-X-----','SN':'----X-------X---','CH':'g-x-g-x-g-x-g-x-'}),
'Rock 3':(16,{'KD':'X---------X-----','SN':'----X-------X---','CH':'g-x-g-x-g-x-g-x-'}),
'Rock 4':(16,{'KD':'X-X-----X-X-----','SN':'----X--X----X---','CH':'g-x-g-x-g-x-g-x-'}),
'Rock 5':(16,{'KD':'X-X-----X-XX----','SN':'----X--X-X--X--X','CH':'g-x-g-x-g-x-g-x-'}),
'Rock 6':(16,{'KD':'XX-----X--XX----','SN':'----X----X--X---','CH':'x-x-x-x-x-x-x-x-'}),
'Funk':(16,{'KD':'X-X-------X-----','SN':'----X--g-g--X---','CH':'x-x-x-xxxxx-x---','OH':'--------------x-'}),
'Reggaeton':(16,{'KD':'X---X---X---X---','SN':'---X--X--x-X--X-','CP':'---X------------','CH':'x---x---x---x---','SH':'ggxxggxxggxxggxx'}),
'Bossa':(32,{'KD':'X-----x-X-----x-X-----x-X-----x-','RS':'X-----X-----X-------X-----X-----','CH':'x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-'}),
'Son 3-2':(16,{'RS':'X--X--X---X-X---'}),
'Rumba':(16,{'RS':'X--X---X--X-X---'}),
}

# Hits with an FX, by beat and lane: the step (from 1), CE's FX and its value. They go in FX 2, as FX 1 is a Slice row's
# slice. A Roll goes on until the lane's next hit, so that hit is always given. Late: how far into the step, in
# 1/48ths of it. Gate Length: how long the note is, 100 a step.
ROLL, LATE, GATE = 3, 2, 20                             # CE's FX_TYPE_ROLL, FX_TYPE_MICROMOVE, FX_TYPE_GATE_LENGTH
TWICE, RISING_3 = 2, 2 * 9 + 3                          # Roll 2; Roll V 3, three hits from silent up


def late(microsteps: int) -> int:
    """The Micro-move value CE starts a note this many microsteps late with: map(value + 1, 0, 100, 1, 48)"""
    return next(m for m in range(101) if 1 + (m + 1) * 47 // 100 >= microsteps)


def gates(**steps: int) -> dict[int, tuple[int, int]]:
    return {int(k[1:]): (GATE, v) for k, v in steps.items()}


THIRD, TWO_THIRDS = (LATE, late(16)), (LATE, late(32))
FX = {
    'Trap 1': {'CH': {29: (ROLL, TWICE), 31: (ROLL, TWICE)}},
    'Trap 2': {'CH': {7: (ROLL, TWICE), 23: (ROLL, TWICE)}},
    'UK drill': {'CH': {16: (ROLL, RISING_3)}},
    'Electro': {'CH': {16: (ROLL, TWICE)}},
    'Tech hse2': {'CH': {6: (LATE, late(20))}},
    'Rumble': {'KD': {i: THIRD for i in range(2, 17, 4)}},
    'Glitchy': {'KD': {i: THIRD for i in range(2, 65, 4)}},
    'Trap 3': {'CH': {i: (ROLL, TWICE) for i in (59, 60, 63, 64, 123, 124, 127, 128)}},
    'Trap 4': {'CH': {**{i: THIRD for i in (14, 26, 30, 58, 62)}, **{i: TWO_THIRDS for i in (15, 27, 31, 59, 63)}}},
    'Drunk': {'SN': {i: (LATE, late(35)) for i in (4, 12, 20, 28, 36)}},
    'Techno 1': {'OH': gates(s1=30, s3=40, s4=60, s7=65, s8=30, s19=40, s20=60, s23=65, s24=30, s30=30, s31=75, s32=50)},
    'Dub tech': {'OH': gates(s11=50, s15=40, s19=55, s31=40, s32=40), 'LT': {9: (LATE, late(31)), 25: (LATE, late(31))}},
    'Dubstep': {'CH': {59: (LATE, late(24)), 60: (LATE, late(12)), 63: (LATE, late(24)), 64: (LATE, late(12))}},
}

# The number a project keeps for a beat (TR T0T's record, mods.bin). They never change, whatever the list's order; 35
# is a saved beat's, since TR T0T 1.0 had 34. A new beat takes the next one. A beat that's gone leaves its number unused, so an
# old project on it shows Custom: 28 was Rock 1 with one more kick, 30 was Half-time (Rock 1 at Speed Half).
IDS = {n: i for i, n in enumerate([
    'House 1', 'House 2', 'House 3', 'Jackin', 'Minimal', 'Tech hse', 'Detroit', 'Thumping', 'Disco', 'Boom bap', 'Hip hop',
    'W. Coast', 'Trap 1', 'Trap 2', 'UK drill', 'Miami', 'Amen', 'DnB', 'Raw DnB', 'Neuro', 'DnB half', 'UKG', '2-step',
    '2-step 2', 'Electro', 'UK broken', 'Rock 1', None, 'Funk', None, 'Bossa', 'Reggaeton', 'Son 3-2', 'Rumba',
    None,
    '90s house', 'Tech hse2', 'Minimal 2', 'Deep hse', 'Rumble', 'Glitchy', 'Trance', 'Eurodance', 'Trap 3', 'Trap 4',
    'Drunk', 'Boom bap2', 'Funk hats', 'Dubstep', 'Synthwave', 'Techno 1', 'Techno 2', 'Techno 3', 'Techno 4', 'Techno 5',
    'Techno 6', 'Dub tech', 'Rock 2', 'Rock 3', 'Rock 4', 'Rock 5', 'Rock 6'], 1) if n}

# The list's order: like beside like
GROUPS = {
    1: ['House 1', 'House 2', 'House 3', '90s house', 'Jackin', 'Deep hse', 'Disco', 'Tech hse', 'Tech hse2',
        'Minimal', 'Minimal 2', 'Detroit', 'Thumping', 'Techno 1', 'Techno 2', 'Techno 3', 'Techno 4', 'Techno 5',
        'Techno 6', 'Dub tech', 'Rumble', 'Glitchy', 'Trance', 'Eurodance', 'Synthwave'],
    2: ['Boom bap', 'Boom bap2', 'Hip hop', 'W. Coast', 'Drunk', 'Funk hats', 'Trap 1', 'Trap 2', 'Trap 3', 'Trap 4',
        'UK drill', 'Miami'],
    3: ['Electro', 'UK broken', 'UKG', '2-step', '2-step 2', 'Dubstep', 'DnB half', 'DnB', 'Raw DnB', 'Neuro',
        'Amen'],
    4: ['Rock 1', 'Rock 2', 'Rock 3', 'Rock 4', 'Rock 5', 'Rock 6', 'Funk', 'Reggaeton', 'Bossa', 'Son 3-2', 'Rumba'],
}

SOURCES = {
    'House 1': 'MusicRadar, 6 four-to-the-floor grooves (step 1); Ableton Learning Music, Rock and house',
    'House 2': 'Native Instruments, 7 drum patterns every producer should know (House)',
    'House 3': 'MusicRadar, Beat Building: classic house',
    '90s house': 'LANDR, 17 drum patterns, video 1',
    'Jackin': "Attack Magazine, Beat Dissected, Jackin' House (the kick's ghost hits left out)",
    'Deep hse': 'LANDR, 17 drum patterns, video 4 (its groove swing left out)',
    'Disco': 'Attack Magazine, Beat Dissected, Loose Disco; Wikipedia, Disco',
    'Tech hse': 'Attack Magazine, Beat Dissected, Chugging Tech House',
    'Tech hse2': 'LANDR, 17 drum patterns, video 2 (its groove swing left out)',
    'Minimal': 'Attack Magazine, Beat Dissected, Minimal House (Perc 3-5 as SH; Perc 1-2 left out)',
    'Minimal 2': 'LANDR, 17 drum patterns, video 3',
    'Detroit': 'Attack Magazine, Beat Dissected, Motor City Detroit Techno',
    'Thumping': 'Attack Magazine, Beat Dissected, Thumping Techno',
    'Techno 1': "Studio Brootle, techno drum patterns, pattern 1 (its hat lengths as Gate Length; the kick's rumble left out)",
    'Techno 2': "Studio Brootle, techno drum patterns, pattern 2 (the kick's and tom's rumbles left out)",
    'Techno 3': 'Studio Brootle, techno drum patterns, pattern 4 (the rumbles and the crash on step 13 left out)',
    'Techno 4': 'Studio Brootle, techno drum patterns, pattern 6',
    'Techno 5': "Studio Brootle, techno drum patterns, pattern 7 (its swing and the kick's rumble left out)",
    'Techno 6': "Studio Brootle, techno drum patterns, pattern 8 (the kick's rumble left out)",
    'Dub tech': 'Studio Brootle, dub techno drum pattern (its hat lengths as Gate Length; the 808 sub as LT)',
    'Rumble': 'LANDR, 17 drum patterns, video 5',
    'Glitchy': 'LANDR, 17 drum patterns, video 6',
    'Trance': 'LANDR, 17 drum patterns, video 14 (its groove swing left out)',
    'Eurodance': 'LANDR, 17 drum patterns, video 15',
    'Synthwave': 'LANDR, 17 drum patterns, video 16',
    'Boom bap': 'Native Instruments, What is boom bap?',
    'Boom bap2': 'LANDR, 17 drum patterns, video 10 (played by hand: put on the grid)',
    'Hip hop': 'Native Instruments, 7 drum patterns every producer should know (Hip-hop)',
    'W. Coast': 'Attack Magazine, Beat Dissected, West Coast Hip-Hop (triangles, vibraslap left out)',
    'Drunk': 'LANDR, 17 drum patterns, video 9 (played by hand: the hits put on the grid, the early snares kept)',
    'Funk hats': 'LANDR, 17 drum patterns, video 11 (played by hand: put on the grid)',
    'Trap 1': 'Native Instruments, How to make a trap beat',
    'Trap 2': 'Native Instruments, 7 drum patterns every producer should know (Trap)',
    'Trap 3': 'LANDR, 17 drum patterns, video 7',
    'Trap 4': 'LANDR, 17 drum patterns, video 8',
    'UK drill': 'Attack Magazine, Beat Dissected, UK Drill, bars 1-2 (velocities and the crash left out)',
    'Miami': 'Attack Magazine, Beat Dissected, Miami Bass',
    'Electro': 'MusicRadar, Beat Building: old school electro',
    'UK broken': "MusicRadar, Beat Building: broken UK techno (the last snare's step is ours)",
    'UKG': 'Attack Magazine, Beat Dissected, UK Garage (loose rims put on the nearest step)',
    '2-step': 'Attack Magazine, Beat Dissected, Create Syncopated 2-Step Grooves Like A Pirate; Wikipedia, 2-step garage',
    '2-step 2': 'Attack Magazine, Beat Dissected, Rolling 2-Step Garage (tambourine 16ths, 808 layer left out)',
    'Dubstep': 'LANDR, 17 drum patterns, video 17',
    'DnB half': 'MusicRadar, 6 jungle and DnB grooves (step 4)',
    'DnB': "Native Instruments, 7 drum patterns every producer should know (Drum 'n' Bass); MusicRadar, 6 jungle and DnB grooves (step 2)",
    'Raw DnB': 'Attack Magazine, Beat Dissected, Raw Drum & Bass',
    'Neuro': 'MusicRadar, 6 jungle and DnB grooves (step 5; no hats given)',
    'Amen': 'Elephant Drums, The famous Amen Break drum groove; Ethan Hein, Building the Amen break; velocities: MusicRadar, Amen-style break',
    'Rock 1': 'Ableton Learning Music, Rock and house; Wikipedia, Backbeat',
    'Rock 2': 'Drum Helper, 20 rock drum beats and patterns, beat 7',
    'Rock 3': 'Drum Helper, 20 rock drum beats and patterns, beat 8',
    'Rock 4': 'Drum Helper, 20 rock drum beats and patterns, beat 11',
    'Rock 5': 'Drum Helper, 20 rock drum beats and patterns, beat 13',
    'Rock 6': 'Drum Helper, 20 rock drum beats and patterns, beat 15',
    'Funk': 'Native Instruments, 7 drum patterns every producer should know (Funk)',
    'Reggaeton': 'MusicRadar, Beat Building: reggaeton; Native Instruments, reggaeton',
    'Bossa': 'Brit + Co, bossa nova groove on the drum set; MusicRadar, bossa nova beats; Wikipedia, Clave (rhythm)',
    'Son 3-2': 'Wikipedia, Clave (rhythm)',
    'Rumba': 'Wikipedia, Clave (rhythm)',
}

NAMES = ["KD", "SN", "CP", "RS", "CH", "OH", "LT", "MT", "HT", "CY", "RD", "CB", "SH", "PC"]  # trtot.h's Name
INC = Path(__file__).resolve().parents[2] / "core" / "mods" / "trtot_beats.inc"


def write_inc() -> None:
    """core/mods/trtot_beats.inc: the firmware's flash tables (trtot.cpp's kBeatTable and kBeatFx)."""
    lines = ["// Modular-Trackular mods. SPDX-License-Identifier: MIT",
             "// Written by tools/docs/trtot_beats.py: TR T0T's ready-made beats. Don't edit by hand.", "",
             "const Beat kBeatTable[] = {"]
    for name, (length, lanes) in P.items():
        cells = ", ".join(f'{{ {NAMES.index(k)}, "{v}" }}' for k, v in lanes.items())
        lines.append(f'    {{ "{name}", {IDS[name]}, {length}, {len(lanes)}, {{ {cells} }} }},')
    lines += ["};", "", "const BeatFx kBeatFx[] = {"]
    for name in P:
        for lane, steps in FX.get(name, {}).items():
            lines += [f"    {{ {IDS[name]}, {NAMES.index(lane)}, {i - 1}, {fx}, {value} }}, // {name}"
                      for i, (fx, value) in sorted(steps.items())]
    lines.append("};")
    INC.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def check() -> None:
    for name, (length, lanes) in P.items():
        assert len(name) <= 9 and all(len(v) == length and not set(v) - set("Xxg-") for v in lanes.values()), name
        assert len(lanes) <= 8 and set(lanes) <= set(NAMES) and length % 16 == 0, name
    assert [n for names in GROUPS.values() for n in names] == list(P) and set(SOURCES) == set(P) == set(IDS)
    assert set(FX) <= set(P)
    for name, lanes in FX.items():
        for lane, steps in lanes.items():
            text = P[name][1][lane]
            for i, (fx, value) in steps.items():
                assert text[i - 1] != "-", (name, lane, i)
                # a Roll ends on the next hit: it's in the beat's next step, or the beat starts with one
                assert fx != ROLL or text[i % len(text)] != "-", (name, lane, i)
                assert fx in (ROLL, LATE, GATE) and 0 <= value <= 100, (name, lane, i)


if __name__ == "__main__":
    check()
    write_inc()
    print(len(P), "beats ok, written to", INC.name)

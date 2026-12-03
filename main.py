#!/usr/bin/env python3
"""3 December 2026: 42 stories, 11 regions. Sources: Reuters, Guardian,
Dawn, PINA and S7 Markets. All editorial facts supplied by the brief.
"""
import binascii
import os
import struct
import zlib

FONT = {
 'A': ("01110","10001","10001","11111","10001","10001","10001"),
 'B': ("11110","10001","10001","11110","10001","10001","11110"),
 'C': ("01111","10000","10000","10000","10000","10000","01111"),
 'D': ("11110","10001","10001","10001","10001","10001","11110"),
 'E': ("11111","10000","10000","11110","10000","10000","11111"),
 'F': ("11111","10000","10000","11110","10000","10000","10000"),
 'G': ("01111","10000","10000","10111","10001","10001","01111"),
 'H': ("10001","10001","10001","11111","10001","10001","10001"),
 'I': ("11111","00100","00100","00100","00100","00100","11111"),
 'J': ("00111","00010","00010","00010","00010","10010","01100"),
 'K': ("10001","10010","10100","11000","10100","10010","10001"),
 'L': ("10000","10000","10000","10000","10000","10000","11111"),
 'M': ("10001","11011","10101","10101","10001","10001","10001"),
 'N': ("10001","11001","10101","10011","10001","10001","10001"),
 'O': ("01110","10001","10001","10001","10001","10001","01110"),
 'P': ("11110","10001","10001","11110","10000","10000","10000"),
 'Q': ("01110","10001","10001","10001","10101","10010","01101"),
 'R': ("11110","10001","10001","11110","10100","10010","10001"),
 'S': ("01111","10000","10000","01110","00001","00001","11110"),
 'T': ("11111","00100","00100","00100","00100","00100","00100"),
 'U': ("10001","10001","10001","10001","10001","10001","01110"),
 'V': ("10001","10001","10001","10001","10001","01010","00100"),
 'W': ("10001","10001","10001","10101","10101","11011","10001"),
 'X': ("10001","10001","01010","00100","01010","10001","10001"),
 'Y': ("10001","10001","01010","00100","00100","00100","00100"),
 'Z': ("11111","00001","00010","00100","01000","10000","11111"),
 '0': ("01110","10001","10011","10101","11001","10001","01110"),
 '1': ("00100","01100","00100","00100","00100","00100","01110"),
 '2': ("01110","10001","00001","00010","00100","01000","11111"),
 '3': ("11110","00001","00001","01110","00001","00001","11110"),
 '4': ("00010","00110","01010","10010","11111","00010","00010"),
 '5': ("11111","10000","10000","11110","00001","00001","11110"),
 '6': ("01110","10000","10000","11110","10001","10001","01110"),
 '7': ("11111","00001","00010","00100","01000","01000","01000"),
 '8': ("01110","10001","10001","01110","10001","10001","01110"),
 '9': ("01110","10001","10001","01111","00001","00001","01110"),
 ' ': ("00000",)*7,
 '.': ("00000",)*6 + ("00100",),
 ',': ("00000",)*5 + ("00100","01000"),
 ':': ("00000","00100","00100","00000","00100","00100","00000"),
 '-': ("00000","00000","00000","11111","00000","00000","00000"),
 '+': ("00000","00100","00100","11111","00100","00100","00000"),
 '/': ("00001","00010","00100","01000","10000","00000","00000"),
 '%': ("11001","11010","00010","00100","01000","01011","10011"),
 '$': ("00100","01111","10100","01110","00101","11110","00100"),
 '!': ("00100","00100","00100","00100","00100","00000","00100"),
 '?': ("01110","10001","00001","00010","00100","00000","00100"),
 "'": ("00100","00100","00000","00000","00000","00000","00000"),
}

FONT['('] = ('00010','00100','01000','01000','01000','00100','00010')
FONT[')'] = ('01000','00100','00010','00010','00010','00100','01000')
FONT['—'] = FONT['-']
FONT['·'] = ('00000','00000','00000','00100','00000','00000','00000')
REQUIRED_GLYPHS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,%+-/:$!?\'()")
if not REQUIRED_GLYPHS.issubset(FONT):
    raise RuntimeError('Bitmap font is missing a required glyph')
PAPER=(248,244,232)
INK=(26,39,48)
RED=(177,48,37)
BLUE=(32,91,125)
SEA=(222,234,232)
LAND=(172,190,177)
PIX=bytearray(PAPER)*1024*1024
AUDIT=[]

def rect(x,y,w,h,c):
    if min(x,y,w,h)<0 or x+w>1024 or y+h>1024:
        raise ValueError('Primitive outside canvas')
    row=bytes(c)*w
    for yy in range(y,y+h):
        start=(yy*1024+x)*3
        PIX[start:start+w*3]=row

def circle(x,y,r,c):
    for dy in range(-r,r+1):
        dx=int((r*r-dy*dy)**0.5)
        rect(x-dx,y+dy,dx*2+1,1,c)

def polygon(points,c):
    for y in range(min(p[1] for p in points),max(p[1] for p in points)+1):
        crossings=[]
        for a,b in zip(points,points[1:]+points[:1]):
            if min(a[1],b[1])<=y<max(a[1],b[1]):
                crossings.append(int(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])))
        crossings.sort()
        for a,b in zip(crossings[::2],crossings[1::2]):
            rect(a,y,b-a+1,1,c)

def text(value,x,y,w,h,scale=1,color=INK,wrap=False):
    lines=[]
    current=''
    for word in value.split(' '):
        if len(word)*6*scale-scale>w:
            raise ValueError('Word overflow: '+word)
        candidate=(current+' '+word).strip()
        if len(candidate)*6*scale-scale>w:
            if not wrap:
                raise ValueError('Width overflow: '+value)
            lines.append(current)
            current=word
        else:
            current=candidate
    lines.append(current)
    if len(lines)*9*scale-2*scale>h:
        raise ValueError('Height overflow: '+value)
    AUDIT.append(value)
    for line_no,line in enumerate(lines):
        for i,ch in enumerate(line):
            if ch not in FONT:
                raise ValueError('Missing glyph: '+ch)
            for yy,row in enumerate(FONT[ch]):
                for xx,bit in enumerate(row):
                    if bit=='1':
                        rect(x+i*6*scale+xx*scale,y+line_no*9*scale+yy*scale,scale,scale,color)

REGIONS = [
    'NORTH AMERICA',
    'LATIN AMERICA',
    'WESTERN EUROPE',
    'EASTERN EUROPE',
    'MIDDLE EAST',
    'AFRICA',
    'SOUTH ASIA',
    'EAST ASIA',
    'SOUTHEAST ASIA',
    'OCEANIA',
    'GLOBAL',
]
COUNTS = [4, 4, 5, 4, 5, 4, 4, 4, 3, 3, 2]
STORIES = [
    (
        1,
        1,
        'SENATE PASSES EPSTEIN FILES BILL',
        '2ND BILL — UNANIMOUS — NOW TO TRUMP',
        '3 DEC 2026',
    ),
    (
        2,
        1,
        'TRUMP: ATTACK DRUG-SMUGGLING STATES',
        'ANY COUNTRY SMUGGLING DRUGS INTO US',
        '3 DEC 2026',
    ),
    (
        3,
        1,
        'US HALTS VISAS FROM 19 COUNTRIES',
        'ALL IMMIGRATION APPS FROZEN AFTER SHOOTING',
        '3 DEC 2026',
    ),
    (
        4,
        1,
        'COURT SPLIT ON ASSAULT-RIFLE BANS',
        'US SUPREME COURT DIVIDED, DEC 3 HEARING',
        '3 DEC 2026',
    ),
    (
        5,
        2,
        'PERU CANDIDATE SURVIVES SHOOTING',
        'BELAUNDE HIT BY BIKER GUNMAN IN LIMA',
        '3 DEC 2026',
    ),
    (
        6,
        2,
        'VENEZUELA SIGNS 85 OIL DEALS',
        '44 FIRMS FROM 16 NATIONS',
        '3 DEC 2026',
    ),
    (
        7,
        2,
        "BOLIVIA TEAR-GAS DRIVERS' STRIKE",
        'DAY 3 OF PROTESTS IN LA PAZ',
        '3 DEC 2026',
    ),
    (
        8,
        2,
        'CHILE FREES FRENCH ATHLETES',
        'HELD OVER OFF-LIMITS GEOGLYPH PHOTOS',
        '3 DEC 2026',
    ),
    (
        9,
        3,
        'GERMANY PLANS $7.3BN SPACE DEFENCE',
        'EURO 6.7BN PACKAGE TO PARLIAMENT',
        '3 DEC 2026',
    ),
    (
        10,
        3,
        'EU UNVEILS ECONOMIC SECURITY PLAN',
        'NEW DOCTRINE TO SHIELD EU MARKET',
        '3 DEC 2026',
    ),
    (
        11,
        3,
        'FRANCE PM FORCES BUDGET THROUGH',
        'BUDGET PASSED WITHOUT A VOTE',
        '3 DEC 2026',
    ),
    (
        12,
        3,
        'EU BOARDS FIRST SHADOW-FLEET TANKER',
        'SPANISH FRIGATE, ARABIAN SEA',
        '3 DEC 2026',
    ),
    (
        13,
        3,
        'UK SUMMONS CHINA AMBASSADOR',
        'OVER STUN-BATON THREAT TO PROTESTERS',
        '3 DEC 2026',
    ),
    (
        14,
        4,
        'KYIV STRIKE KILLS 4, WOUNDS 27',
        'GERMAN EMBASSY DAMAGED IN ATTACK',
        '3 DEC 2026',
    ),
    (
        15,
        4,
        'PUTIN IN 5-HOUR TALKS WITH US ENVOYS',
        'UKRAINE PEACE OUTLINES ON TABLE',
        '3 DEC 2026',
    ),
    (
        16,
        4,
        "RUBIO WARNS OF 'UNIMAGINABLE' SPILLOVER",
        'IF UKRAINE WAR SPREADS BEYOND BORDERS',
        '3 DEC 2026',
    ),
    (
        17,
        4,
        'ESTONIA SHUTS ROAD BORDER TO RUSSIA',
        'SECURITY FEARS CITED',
        '3 DEC 2026',
    ),
    (
        18,
        5,
        'IRAN VOWS OIL-TERMINAL RETALIATION',
        'IF ITS ENERGY SITES ARE STRUCK',
        '3 DEC 2026',
    ),
    (
        19,
        5,
        '2 MORE TANKERS HIT HORMUZ MINES',
        'IRGC CLAIM — UNCONFIRMED',
        '3 DEC 2026',
    ),
    (
        20,
        5,
        'ISRAEL RAZES 6 SETTLER OUTPOSTS',
        'RARE WEST BANK CRACKDOWN, 13 ARRESTED',
        '3 DEC 2026',
    ),
    (
        21,
        5,
        'EISENKOT NEARS NEW ISRAELI GOVERNMENT',
        'COALITION TALKS CLOSE TO DEAL',
        '3 DEC 2026',
    ),
    (
        22,
        5,
        'SAUDIS DOWN HOUTHI MISSILE AT JAZAN',
        'COALITION INTERCEPTS BALLISTIC MISSILE',
        '3 DEC 2026',
    ),
    (
        23,
        6,
        '122 BODIES IN CAPE TOWN FUNERAL PROBE',
        'POLICE INVESTIGATE PARLOUR FRAUD',
        '3 DEC 2026',
    ),
    (
        24,
        6,
        'HUNDREDS FEARED DEAD OFF MAURITANIA',
        'BOAT INCIDENT IN ATLANTIC',
        '3 DEC 2026',
    ),
    (
        25,
        6,
        'EBOLA VACCINE TRIAL STARTS IN CONGO',
        'FIRST JABS IN BUNIA — 6,000+ DEAD',
        '3 DEC 2026',
    ),
    (
        26,
        6,
        'SENEGAL ASKS TIKTOK TO CUT BOAT CLIPS',
        'AMID SURGE IN DEATHS AT SEA',
        '3 DEC 2026',
    ),
    (
        27,
        7,
        'INDIA PASSES DELIMITATION BILL',
        '363 VOTES — 850 SEATS, 33% WOMEN',
        '3 DEC 2026',
    ),
    (
        28,
        7,
        'SENSEX SLIDES 852 POINTS',
        'CLOSES 83,630 — NIFTY 25,670',
        '3 DEC 2026',
    ),
    (
        29,
        7,
        'TATA POURS RS 11,500 CRORE INTO AIR INDIA',
        'AFTER RS 22,238 CRORE ANNUAL LOSS',
        '3 DEC 2026',
    ),
    (
        30,
        7,
        '6 ANTI-DRUG OFFICERS KILLED IN PAKISTAN',
        'GUNMEN ATTACK NARCOTICS TEAM',
        '3 DEC 2026',
    ),
    (
        31,
        8,
        'KIM IN BEIJING ON FIRST STATE VISIT',
        'FIRST IN 15 YEARS — XI PLEDGE CLOSER TIES',
        '3 DEC 2026',
    ),
    (
        32,
        8,
        'YEN BREAKS 160 PER DOLLAR',
        'WEAKEST SINCE JULY — TOKYO WARNS ACTION',
        '3 DEC 2026',
    ),
    (
        33,
        8,
        "CHINA'S SPACE TOURISM TAKES OFF",
        '600+ FIRMS SELLING TRIP TICKETS',
        '3 DEC 2026',
    ),
    (
        34,
        8,
        'NVIDIA HALTS AI CHIPS TO SE ASIA',
        'UNDER NEW US EXPORT CONTROLS',
        '3 DEC 2026',
    ),
    (
        35,
        9,
        'SINGAPORE PM VISITS HO CHI MINH CITY',
        'WONG IN VIETNAM, DEC 3',
        '3 DEC 2026',
    ),
    (
        36,
        9,
        'MALAYSIA STEPS UP BORDER WATCH',
        'PM WARNS OF MOSSAD ACTIVITY',
        '3 DEC 2026',
    ),
    (
        37,
        9,
        'VIETNAM NEARS FIRST PAPAL VISIT',
        'HOLY SEE TALKS ADVANCE',
        '3 DEC 2026',
    ),
    (
        38,
        10,
        'PNG REJECTS BOUGAINVILLE INDEPENDENCE',
        'PARLIAMENT VOTE NO — PM PLEDGES PATHWAY',
        '3 DEC 2026',
    ),
    (
        39,
        10,
        'PACIFIC TUNA LIMIT SET AT 56,096 T',
        'ALBACORE CATCH CAP, PORT VILA',
        '3 DEC 2026',
    ),
    (
        40,
        10,
        'SEVENS HEADS TO CAPE TOWN',
        'HSBC SVNS 10TH ANNIVERSARY',
        '3 DEC 2026',
    ),
    (
        41,
        11,
        'WORLD MOURNS BUFFETT, 96',
        'OBAMA, CLINTON LEAD TRIBUTES — ABEL SUCCEEDS',
        '3 DEC 2026',
    ),
    (
        42,
        11,
        'NOVEMBER PASSES +2C FOR FIRST TIME',
        'COPERNICUS: HOTTEST NOVEMBER ON RECORD',
        '3 DEC 2026',
    ),
]

def render():
    rect(18,18,8,66,RED)
    text('THE WORLD IN ONE PAGE',38,20,960,35,4)
    text('3 DECEMBER 2026',40,62,440,20,2,RED)
    text('42 STORIES · 11 REGIONS · ONE DAY',530,66,470,16,2,BLUE)
    rect(18,94,988,2,INK)
    figures=[('$95','BRENT'),('160/$','YEN'),('-852','SENSEX'),('850','SEATS'),('122','BODIES'),('6,000+','EBOLA DEATHS'),('56,096','TUNA TONNES'),('6.7BN','EURO')]
    assert len(figures)==8
    for i,(big,label) in enumerate(figures):
        x=24+i*124
        text(big,x,107,119,20,2,RED)
        text(label,x,135,119,9)
    rect(18,158,988,139,SEA)
    shapes=[
        [(113,176),(220,164),(310,182),(285,210),(232,223),(213,245),(170,220)],
        [(247,236),(296,245),(307,264),(280,289),(266,270)],
        [(480,181),(527,173),(554,188),(519,204),(480,198)],
        [(484,208),(551,206),(574,232),(548,276),(517,270),(494,238)],
        [(551,177),(710,165),(833,181),(866,202),(805,227),(731,215),(688,246),(650,219),(568,210)],
        [(795,252),(855,243),(888,269),(861,284),(809,279)],
    ]
    for shape in shapes:
        polygon(shape,LAND)
    badges=[(204,199),(280,260),(487,183),(551,181),(588,220),(524,241),(673,229),(767,197),(751,247),(856,265),(939,189)]
    assert len(badges)==len(REGIONS)==11
    for i,(x,y) in enumerate(badges,1):
        circle(x,y,12,BLUE)
        text(str(i),x-(3 if i<10 else 6),y-3,14,7,1,PAPER)
    text('REGION LOCATOR / 01-11',34,279,300,9,1,BLUE)
    for n,(story_number,region_id,headline,sub,date) in enumerate(STORIES):
        col,row=divmod(n,14)
        x=18+col*332
        y=310+row*42
        r=region_id
        rect(x,y,324,40,(239,235,222) if r%2 else (229,235,231))
        rect(x,y,3,40,RED if r%2 else BLUE)
        text('%02d'%r,x+8,y+5,16,7,1,RED)
        region_start=(n==0 or STORIES[n-1][1]!=r)
        if region_start:
            text(REGIONS[r-1],x+31,y+2,286,9,1,BLUE)
            text(headline,x+31,y+11,286,18,1,INK,True)
            text(sub,x+8,y+30,310,9)
        else:
            text(headline,x+31,y+4,286,18,1,INK,True)
            text(sub,x+8,y+28,310,9)
    rect(18,905,988,2,RED)
    text('THE DAY / UTC',22,914,220,15,2,RED)
    times=[
        '00:45',
        '01:12',
        '02:21',
        '03:43',
        '05:01',
        '05:26',
        '07:03',
        '08:29',
    ]
    events=[
        'OIL RISES IN ASIAN TRADE, BRENT NEAR $95',
        'IRAN VOWS TO BREAK US NAVAL BLOCKADE',
        'KYIV STRIKE KILLS 4, WOUNDS 27',
        'ISRAEL HIGH COURT ASKED TO FREEZE DEATH-PENALTY LAW',
        'BENNETT RULES OUT MINORITY GOVERNMENT',
        'REUTERS WORLD SUMMARY PUBLISHED',
        'UZBEKISTAN CUTS 100,000 FAMILIES FROM POOR REGISTRY',
        'EGYPT COURT ORDERS 2M-POUND PAYOUT IN SINGER CASE',
    ]
    assert len(times)==len(events)==8
    for i,(time,event) in enumerate(zip(times,events)):
        x=22+i*124
        text(time+' UTC',x,937,120,9,1,RED)
        text(event,x,952,118,43,1,INK,True)
    text('DATE CHECK: 42/42 STORIES DATED 3 DEC 2026 · SOURCES: REUTERS / GUARDIAN / DAWN / PINA / S7 MARKETS',22,1009,980,9)

def chunk(kind,data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',binascii.crc32(kind+data)&0xffffffff)

def main():
    assert len(STORIES)==42 and len(REGIONS)==11 and sum(COUNTS)==42
    assert [story[0] for story in STORIES]==list(range(1,43))
    assert all(story[4]=='3 DEC 2026' for story in STORIES)
    assert [sum(story[1]==region for story in STORIES) for region in range(1,12)]==COUNTS
    render()
    assert all(story[2] in AUDIT for story in STORIES)
    raw=b''.join(b'\x00'+PIX[y*3072:(y+1)*3072] for y in range(1024))
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1024,1024,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')
    destination=os.environ.get('MAKEFUN_OUTPUT_DIR',os.path.join(os.path.dirname(os.path.abspath(__file__)),'out'))
    os.makedirs(destination,exist_ok=True)
    with open(os.path.join(destination,'entry.png'),'wb') as f:
        f.write(png)
    print('TEXT AUDIT: %d strings checked / 0 overflows'%len(AUDIT))

# Layout bands are kept in top-to-bottom order so each region of the page has
# a fixed, reviewable rectangle and no later drawing pass can cover earlier
# information unexpectedly. The raster is RGB and every primitive clips only
# at the canvas edge; text is stricter and refuses any declared box overflow.
#
# Pixel columns are six cells apart and seven bitmap rows are nine cells apart
# when leading is included. This gives every wrapped headline a stable baseline
# and makes its measured width match the audit. Every text call is added to the
# same audit list, including repeated dates, region captions and timeline data.
#
# Story records are ordered in the same reading sequence as the 11 regions.
# Each carries a consecutive source index, an explicit region number and the
# report date, so validation can detect a missing, duplicated or misgrouped
# card before the PNG is written. The title shown in the footer summarizes the
# verified date for all 42 records.
#
# The map is an intentionally schematic locator rather than a geographic
# projection. Each badge uses the same numeric key as its story cards; the
# muted polygon silhouettes preserve whitespace for badges and avoid overdraw.
# North and South America occupy the west side, Africa sits beneath Europe,
# Asia spans the right half and Australia anchors the lower-right corner.
#
# The key-number row uses eight independent cells and the UTC timeline uses
# eight equal-width event cells. Their text boxes are measured separately so a
# long fact cannot spill into its neighbor. The footer is held at the final
# baseline and is validated by the same glyph and box-width rules.
#
# PNG encoding writes one unfiltered RGB scanline per row. Chunk lengths use
# network byte order, CRC covers each chunk type and payload, and IDAT uses a
# fixed compression level. No current time, random state, external font, image
# asset, network lookup or environment variable other than the output directory
# influences the pixel bytes.

if __name__=='__main__':
    main()
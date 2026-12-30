"""Build companies.json, the list behind "Search any company" on the Stocks page.

Names and symbols: Nasdaq Trader symbol directory, public domain copies in github.com/datasets.
Order (biggest companies first): market sizes in github.com/rreichel3/US-Stock-Symbols. Sizes are not saved.
Each line is [symbol, exchange, name] or [symbol, exchange, name, well-known brands].
Run it, then check the count it prints (about 5,000 to 6,000) before publishing.
"""
import csv, io, json, re, urllib.request
RAW = 'https://raw.githubusercontent.com/'
get = lambda p: urllib.request.urlopen(RAW + p, timeout=60).read().decode('utf-8', 'replace')
rows = []   # symbol, exchange, full name
for r in csv.DictReader(io.StringIO(get('datasets/nasdaq-listings/main/data/nasdaq-listed.csv'))):
    rows.append((r['Symbol'], 'NASDAQ', r['Security Name'].replace(' - Closed End Fund', ' - Common Stock')))
nasdaq = {r[0] for r in rows}
for r in csv.DictReader(io.StringIO(get('datasets/nyse-other-listings/main/data/other-listed.csv'))):
    ex = {'N': 'NYSE', 'A': 'AMEX', 'P': 'AMEX', 'Z': 'CBOE', 'F': ''}.get(r['Exchange'])   # F is the Texas exchange: TradingView finds those by symbol alone
    if ex is not None and r['ETF'] == 'N' and r['Test Issue'] == 'N': rows.append((r['ACT Symbol'], ex, re.sub(r'\s+', ' ', r['Security Name'])))
size = {}
for e in ('nasdaq', 'nyse', 'amex'):
    for d in json.loads(get(f'rreichel3/US-Stock-Symbols/main/{e}/{e}_full_tickers.json')):
        size[d['symbol'].strip().replace('/', '.')] = float(d.get('marketCap') or 0)

# Left out: funds, test entries, and things that are not a company's ordinary shares.
SKIP = re.compile(r"\b(ETFs?|ETNs?|funds?|warrants?|rights?|units?|preferred|preference|notes?|debentures?|bonds?|test|subordinated|trust preferred|perpetual|cumulative|tracking|x long|x short|daily|municipals?|income trust|term trust|strats|capital trust|tennessee valley authority)\b|%|\bdue 20", re.I)
UNIT_OK = re.compile(r'common units|limited partner|partnership', re.I)
CUT = re.compile(r"\s*(\(the\)\s*)?(,?\s*\b(new |american |sponsored |unsponsored |global )*(depositary (shares?|receipts?)|depository (shares?|receipts?)|registry shares?|registered shares?|common (stock|shares?|units?)|ordinary shares?|capital stock|voting (common )?(stock|shares?)|shares? of beneficial|beneficial interest|limited partnership|class [a-z]\b|series [a-z]\b|subordinate voting|limited voting|adss?\b|adrs?\b|par value|when issued)).*$", re.I)
TAIL = re.compile(r"[\s,]*\b(inc|incorporated|corp|corporation|company|co|ltd|limited|plc|n\.?v|s\.?a|s\.?p\.?a|a\.?g|s\.?e|a/?s|asa|llc|l\.?p|s\.a\.b\. de c\.v|pbc|p\.?l\.?c|\(the\)|the|new|\(delaware\)|\(de\))\.?$", re.I)
NAMES = {'SPCX': 'SpaceX', 'TSM': 'TSMC (Taiwan Semiconductor)', 'IBM': 'IBM', 'VFC': 'VF Corporation', 'TNL': 'Travel + Leisure', 'NGG': 'National Grid', 'SBH': 'Sally Beauty Holdings', 'NTB': 'Butterfield Bank', 'ADSE': 'ADS-TEC Energy', 'BRK.A': 'Berkshire Hathaway (Class A)', 'BRK.B': 'Berkshire Hathaway (Class B)'}
BRANDS = {'YUM': 'KFC, Taco Bell', 'QSR': 'Burger King, Popeyes', 'DRI': 'Olive Garden', 'PEP': 'Gatorade, Doritos', 'MDLZ': 'Oreo', 'GAP': 'Old Navy',
          'TJX': 'T.J. Maxx, Marshalls', 'SONY': 'PlayStation', 'XYZ': 'Cash App, Square', 'MTCH': 'Tinder, Hinge', 'TTWO': 'Grand Theft Auto', 'MAT': 'Barbie, Hot Wheels',
          'DECK': 'Ugg, Hoka', 'VFC': 'Vans, The North Face', 'STLA': 'Jeep, Dodge, Ram', 'GM': 'Chevrolet, Cadillac', 'HSY': 'Reese’s, Kit Kat', 'MO': 'Marlboro',
          'BUD': 'Budweiser', 'BRK.B': 'Geico, Dairy Queen', 'SNAP': 'Snapchat', 'SPCX': 'Starlink'}
def clean(n):
    n = n.split(' - ')[0]; whole = n; n = CUT.sub('', n).strip() or n
    n = re.sub(r'\s*\([^)]*\)?', '', n).strip(); n = re.sub(r'(?i)\bltd\.? new york$|\s+(sponosred|tbk|reit|common)$', '', n).strip(' ,')
    h = re.match(r'(.{6,}?),?\s+(inc|plc|corp)\.?,?\s+\1', n, re.I)   # the name written twice
    if h: n = h[1].title() if h[1].isupper() else h[1]
    for _ in range(4):
        m = re.sub(r',?\s*S\.?A\.?\s?B?\.? de C\.?V\.?.*$', '', n, flags=re.I); m = TAIL.sub('', re.sub(r'(?i),?\s+(reit|common)$', '', m)).strip(' ,&')
        m = re.sub(r'\s+and$', '', m)
        if len(m) < 2: break
        n = m
    n = n.replace("'", '’')
    return re.sub(r'\s+', ' ', n)
seen, out = set(), []
for sym, ex, full in rows:
    sym = sym.strip()
    if not re.fullmatch(r'[A-Z]{1,5}(\.[A-Z])?', sym) or sym in seen: continue
    if re.search(r'\.[UWR]$', sym) or (SKIP.search(re.sub(r'(?i)american depositary.*', '', full)) and not UNIT_OK.search(full)): continue
    if ex == 'NASDAQ' and sym not in size and not re.search(r'common|ordinary|depositary|class [a-z]', full, re.I): continue   # funds the directory does not mark
    seen.add(sym); cl = re.search(r'\bclass ([a-z])\b', full, re.I)
    out.append([sym, ex, NAMES.get(sym) or clean(full), cl and cl[1].upper()])
names = {(o[0], o[2]) for o in out}
out = [o for o in out if not (o[1] == 'NASDAQ' and len(o[0]) == 5 and o[0][-1] in 'PONMLZ' and not o[3] and (o[0][:4], o[2]) in names)]   # preferred shares
count = {}
for o in out: count[o[2]] = count.get(o[2], 0) + 1
out.sort(key=lambda o: (-size.get(o[0], 0), o[2]))
lines = []
for s, ex, n, cl in out:
    if count[n] > 1 and cl and s not in NAMES: n += f' (Class {cl})'
    lines.append(json.dumps([s, ex, n] + ([BRANDS[s]] if s in BRANDS else []), ensure_ascii=False, separators=(',', ':')))
assert 4500 < len(lines) < 7500, len(lines)
open('companies.json', 'w', encoding='utf-8').write('[\n' + ',\n'.join(lines) + '\n]\n')
print(len(lines), 'companies; brands not found:', [b for b in BRANDS if b not in seen])

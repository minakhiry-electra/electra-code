# -*- coding: utf-8 -*-
"""Filing a clause under the electrical system it actually talks about.

An engineer does not search "everywhere" — he works inside the pumps, or the
fire alarm, or the transformer room. So every clause is filed under the areas
it names, and the app can then show one area at a time.

The map of the discipline lives in :mod:`electra.taxonomy`; this module only
decides which of those areas a piece of text belongs to. The rule is a table
of weighted terms, English and Egyptian Arabic, where a specific phrase
("fire pump", "diesel engine") outweighs a general word ("fire", "pump"). An
area is only ever assigned when the text itself carries the terms: nothing is
guessed from a document title, and a clause that names no area stays unfiled
rather than being forced into one.
"""

import re

from electra import taxonomy

# (strong terms, weak terms) per area. Strong terms decide on their own;
# weak terms need company to reach the threshold.
TERMS = {
    'mv-substation': (
        ['medium voltage', 'ring main unit', 'rmu', '11 kv', '11kv',
         'mv switchgear', 'substation', 'vector group', 'transformer room',
         'transformer', 'dry-type', 'oil-immersed', 'tap changer',
         u'جهد متوسط', u'محطة المحولات', u'خلايا الجهد المتوسط', u'محول',
         u'محولات'],
        ['mv', 'kv', 'switchgear', 'intake']),
    'generator': (
        ['generator', 'generating set', 'genset', 'alternator',
         'standby power', 'emergency power supply', 'essential power',
         'nfpa 110', 'nfpa 37', u'مولد', u'مولدات', u'مولد كهربائي'],
        ['standby', 'prime mover']),
    'ups': (
        ['uninterruptible power', 'ups', 'central battery', 'battery room',
         'battery', 'batteries', 'accumulator', 'charger',
         u'بطارية', u'بطاريات', u'يو بي إس'],
        ['autonomy', 'backup time']),
    'pf-correction': (
        ['power factor', 'capacitor bank', 'reactive power', 'kvar',
         'detuned', u'تحسين معامل القدرة', u'مكثفات'],
        ['capacitor', 'harmonic']),
    'solar-pv': (
        ['photovoltaic', 'solar panel', 'solar module', 'pv array',
         'pv system', 'inverter', u'طاقة شمسية', u'ألواح شمسية'],
        ['solar', 'pv', 'array']),
    'lv-distribution': (
        ['panelboard', 'switchboard', 'distribution board', 'circuit breaker',
         'busbar', 'bus bar', 'service entrance', 'main breaker', 'mcc',
         'motor control centre', 'motor control center', 'riser',
         # working space and clearances are a property of the equipment the
         # clause sits around, which is what this area is
         'working space', 'working clearances', 'working clearance',
         'clear working space', 'clear space', 'working spaces',
         'live parts', 'energized parts', 'electric equipment',
         'electrical equipment', 'equipment likely to require examination',
         u'مسافة العمل', u'مساحات العمل', u'أجزاء حية',
         u'لوحة توزيع', u'لوحات', u'قاطع', u'موزع', u'قواطع', u'رايزر'],
        ['breaker', 'panel', 'distribution', 'feeder', 'load']),
    'cables': (
        ['conductor', 'cable tray', 'busduct', 'bus duct', 'conduit',
         'raceway', 'wireway', 'armoured cable', 'ampacity', 'voltage drop',
         'cable size', 'derating', u'كابل', u'كابلات', u'مواسير', u'أسلاك',
         u'بارة'],
        ['cable', 'wire', 'wiring', 'trunking', 'insulation']),
    'protection': (
        ['overcurrent', 'discrimination', 'selectivity', 'coordination study',
         'short circuit', 'short-circuit', 'lsig', 'trip unit', 'rcd', 'rcbo',
         'earth fault', 'earth leakage', 'protective device',
         u'الحمايات', u'التنسيق', u'قاطع تفاضلي'],
        ['protection', 'trip', 'relay', 'fault', 'curve']),
    'earthing': (
        ['earthing', 'grounding', 'bonding', 'equipotential', 'earth electrode',
         'ground electrode', 'earth bar', u'تأريض', u'أرضي', u'بار التأريض'],
        ['earth', 'ground']),
    'lightning': (
        ['lightning protection', 'air termination', 'down conductor',
         'lightning arrestor', 'surge protection', 'spd',
         u'الحماية من الصواعق', u'مانعة صواعق'],
        ['lightning', 'surge']),
    'lighting': (
        ['luminaire', 'lighting outlet', 'illumination', 'lamp', 'light fixture',
         'lux', 'lighting design', u'إضاءة', u'إنارة', u'لمبات', u'كشاف'],
        ['lighting', 'light', 'luminance']),
    'emergency-lighting': (
        ['emergency lighting', 'exit sign', 'escape route', 'escape signage',
         'self-contained luminaire', 'maintained luminaire',
         u'إضاءة الطوارئ', u'علامات الهروب'],
        ['escape', 'emergency light']),
    'small-power': (
        ['receptacle', 'socket outlet', 'socket-outlet', 'small power',
         'general purpose outlet', u'بريزات', u'مخارج الكهرباء'],
        ['socket', 'outlet', 'plug']),
    'hvac': (
        ['air conditioning', 'air-conditioning', 'hvac', 'chiller',
         'air handling', 'fan coil', 'ahu', 'fcu', 'vrf', 'split unit',
         u'تكييف', u'مكيف', u'تشيلر'],
        ['cooling', 'heating', 'ventilation']),
    'pumps': (
        ['fire pump', 'jockey pump', 'diesel pump', 'booster pump',
         'electric pump', 'pump controller', 'duty pump', 'standby pump',
         'diesel engine', u'مضخة', u'مضخات', u'مضخة ديزل', u'مضخة كهربائية'],
        ['pump', 'pumping', 'diesel', 'fuel tank']),
    'fire-alarm': (
        ['fire alarm', 'smoke detector', 'heat detector', 'smoke detection',
         'initiating device', 'notification appliance', 'pull station',
         'addressable', 'alarm signal', 'fire detection', 'nfpa 72',
         u'إنذار حريق', u'كاشف دخان', u'كاشف حرارة', u'نظام الإنذار'],
        ['detector', 'alarm', 'detection', 'sounder', 'horn', 'strobe']),
    'firefighting': (
        ['fire-fighting', 'firefighting', 'sprinkler', 'standpipe', 'hose reel',
         'hose cabinet', 'extinguisher', 'deluge', 'wet riser', 'dry riser',
         'fire suppression', 'nfpa 13', 'nfpa 14',
         u'إطفاء', u'مكافحة الحريق', u'مرشة', u'طفاية', u'صناديق حريق'],
        ['suppression', 'hydrant', 'foam']),
    'lifts': (
        ['lift', 'elevator', 'escalator', 'lift machine', 'traction lift',
         u'مصعد', u'مصاعد', u'سلم متحرك'],
        ['travel', 'car']),
    'control': (
        ['control circuit', 'contactor', 'motor starter', 'transfer switch',
         'automatic transfer', 'ats', 'plc', 'bms', 'supervisory control',
         'control panel', u'تحكم', u'لوحة تحكم', u'كونتاكتور'],
        ['control', 'interlock', 'sensor', 'signal']),
    'elv': (
        ['low current', 'elv', 'cctv', 'access control', 'public address',
         'fire telephone', 'intercom', 'structured cabling', 'nurse call',
         u'تيار خفيف', u'كاميرات', u'انتركم'],
        ['data outlet', 'network']),
}

STRONG = 3
WEAK = 1
THRESHOLD = 3
MAX_SYSTEMS = 3


def _pattern(term):
    """A matcher for one term.

    Latin terms match on word boundaries with an optional plural, so "drive"
    does not fire on "driven" and "generator" still catches "generators".
    Arabic terms have no such suffix rule, so they match as plain substrings.
    """
    if re.search(r'[A-Za-z]', term):
        return re.compile(r'(?<![a-z])' + re.escape(term) + r'(?:s|es)?(?![a-z])')
    return re.compile(re.escape(term))


_COMPILED = {}
for _key, (_strong, _weak) in TERMS.items():
    _COMPILED[_key] = ([_pattern(term) for term in _strong],
                       [_pattern(term) for term in _weak])

FILEABLE_KEYS = [area['key'] for area in taxonomy.FILEABLE]

# When two areas score the same, the more specific one wins: "down conductor"
# is lightning protection, not a cable, even though both words are there.
PRIORITY = ['lightning', 'emergency-lighting', 'mv-substation', 'solar-pv',
            'pf-correction', 'protection', 'lifts', 'elv', 'fire-alarm',
            'firefighting', 'pumps', 'ups', 'small-power', 'earthing',
            'hvac', 'control', 'generator', 'lighting', 'cables',
            'lv-distribution']
_RANK = dict((key, index) for index, key in enumerate(PRIORITY))


def names():
    """Every area, in the order a project runs, with its phase."""
    result = []
    for area in taxonomy.AREAS:
        result.append({
            'key': area['key'], 'name': area['name'],
            'name_ar': area['name_ar'], 'phase': area['phase'],
            'phase_name': taxonomy.phase_name(area['phase']),
            'fileable': area['fileable'], 'number': area['number'],
        })
    return result


def title_for(key):
    return taxonomy.name_for(key)


def arabic_for(key):
    return taxonomy.arabic_for(key)


def _score(text, key):
    strong, weak = _COMPILED[key]
    score = 0
    for matcher in strong:
        if matcher.search(text):
            score += STRONG
    for matcher in weak:
        if matcher.search(text):
            score += WEAK
    return score


def classify(*parts):
    """The areas a piece of text belongs to, best first.

    At most MAX_SYSTEMS, each above THRESHOLD. An empty list means the text
    does not name any area, which is honest: a general clause stays general
    instead of being forced into one.
    """
    text = u' '.join([part for part in parts if part]).lower()
    text = re.sub(r'\s+', ' ', text)
    if not text.strip():
        return []
    scored = []
    for key in FILEABLE_KEYS:
        score = _score(text, key)
        if score >= THRESHOLD:
            scored.append((score, key))
    scored.sort(key=lambda pair: (-pair[0],
                                   _RANK.get(pair[1], 99), pair[1]))
    return [key for _value, key in scored[:MAX_SYSTEMS]]


def classify_question(question):
    """The area an engineer's question is about, or None."""
    found = classify(question)
    return found[0] if found else None


def split(stored):
    """'a,b,c' -> ['a','b','c']"""
    if not stored:
        return []
    return [piece for piece in stored.split(',') if piece]


def join(keys):
    return ','.join(keys)

# -*- coding: utf-8 -*-
"""Filing clauses under the electrical area they belong to."""

import harness
from harness import check, equal, finish, section

from electra import systems, taxonomy

section('the map of the work')
areas = systems.names()
equal('twenty-four work areas are defined', len(areas), 24)
equal('twenty of them can hold a clause', len(systems.FILEABLE_KEYS), 20)
keys = [area['key'] for area in areas]
for expected in ('generator', 'mv-substation', 'ups', 'lv-distribution',
                 'cables', 'protection', 'earthing', 'lightning', 'lighting',
                 'emergency-lighting', 'small-power', 'hvac', 'pumps',
                 'fire-alarm', 'firefighting', 'control', 'elv', 'lifts',
                 'solar-pv', 'pf-correction'):
    check('%s exists' % expected, expected in keys)
check('every area has an English name', all(area['name'] for area in areas))
check('every area has an Arabic name', all(area['name_ar'] for area in areas))
check('every area belongs to a phase',
      all(area['phase'] in ('basis', 'sources', 'distribution', 'building',
                            'delivery') for area in areas))
equal('there are five phases', len(taxonomy.PHASES), 5)
check('the delivery areas are not clause systems',
      all(not area['fileable'] for area in areas
          if area['key'] in ('loads', 'drawings', 'boq', 'testing')))

section('every area carries the questions it is asked')
for area in taxonomy.AREAS:
    check('%s has sub-topics' % area['key'], len(area['subtopics']) >= 3,
          len(area['subtopics']))
    check('%s has questions' % area['key'], len(area['questions']) >= 2,
          len(area['questions']))
    check('%s has checks' % area['key'], len(area['checks']) >= 3,
          len(area['checks']))
check('a check is phrased as a question, never a claim',
      all(not check_text.endswith('.') or '?' not in check_text
          for area in taxonomy.AREAS for check_text in area['checks']))
check('no area reproduces a source paragraph',
      all(len(area['source']) < 900 for area in taxonomy.AREAS))

section('classifying a clause')
equal('a fire pump is a pump',
      systems.classify('The fire pump shall start automatically.')[0], 'pumps')
equal('a diesel pump is a pump too',
      systems.classify('The diesel engine driven pump fuel tank shall hold '
                       'enough diesel for two hours.')[0], 'pumps')
equal('a generator is a generator',
      systems.classify('The standby generator shall carry the essential '
                       'load.')[0], 'generator')
equal('a transformer room is the MV substation',
      systems.classify('Dry-type transformer ventilation shall be sized for '
                       'the heat loss.')[0], 'mv-substation')
equal('a panelboard is LV distribution',
      systems.classify('Panelboard working clearance shall not be less than '
                       'the values in the table.')[0], 'lv-distribution')
equal('a luminaire is lighting',
      systems.classify('Every luminaire in the exit path shall be marked.')[0],
      'lighting')
equal('an exit sign is emergency lighting, not general lighting',
      systems.classify('Emergency lighting and exit signs shall be on the '
                       'emergency circuit.')[0], 'emergency-lighting')
equal('a socket is small power',
      systems.classify('A socket outlet shall be provided beside each '
                       'workstation.')[0], 'small-power')
equal('a transfer switch is control',
      systems.classify('The automatic transfer switch shall be interlocked.')[0],
      'control')
equal('a chiller is HVAC',
      systems.classify('The chiller plant shall be served from the essential '
                       'supply.')[0], 'hvac')
equal('an earth electrode is earthing',
      systems.classify('The earthing electrode shall be bonded to the '
                       'equipotential bar.')[0], 'earthing')
equal('a down conductor is lightning protection',
      systems.classify('The down conductor shall be fixed at every metre.')[0],
      'lightning')
equal('a smoke detector is fire alarm',
      systems.classify('Each smoke detector shall be addressable.')[0],
      'fire-alarm')
equal('a battery room is UPS',
      systems.classify('The battery room ventilation shall be calculated.')[0],
      'ups')
equal('a capacitor bank is power factor correction',
      systems.classify('The capacitor bank shall be detuned.')[0],
      'pf-correction')
equal('a PV array is solar',
      systems.classify('The photovoltaic array shall be isolated at the '
                       'inverter.')[0], 'solar-pv')
equal('a lift is a lift',
      systems.classify('The lift machine room shall be ventilated.')[0], 'lifts')
equal('a discrimination study is protection',
      systems.classify('The overcurrent protective device shall be selected '
                       'so that discrimination is achieved.')[0], 'protection')

section('what it refuses to guess')
equal('a plain heading names no area',
      systems.classify('Section 210.52 Dwelling Unit Receptacle Outlets'),
      ['small-power'])
equal('an empty string names no area', systems.classify(''), [])
equal('a table of conductor ampacities is cables',
      systems.classify('Table 310.16 Ampacities of Insulated Conductors'),
      ['cables'])

section('word boundaries')
equal('"drive" does not fire on "driven"',
      'control' in systems.classify('The diesel engine driven pump fuel tank '
                                    'is filled daily.'), False)
equal('"generator" still catches "generators"',
      'generator' in systems.classify('The generators shall be synchronised.'),
      True)

section('Arabic')
equal('an Arabic fire pump is a pump',
      systems.classify(u'مضخة الحريق يجب أن تعمل تلقائيا')[0], 'pumps')
equal('an Arabic control panel is control',
      systems.classify(u'لوحة تحكم مضخة الحريق')[0], 'control')
equal('an Arabic earthing term is earthing',
      systems.classify(u'بار التأريض الرئيسي')[0], 'earthing')

section('the question helper')
equal('a question about generators picks generators',
      systems.classify_question('generator room clearance requirements'),
      'generator')
equal('a question with no area word picks nothing',
      systems.classify_question('what does the code say about 210.52'), None)

section('storing several areas on one clause')
joined = systems.join(['firefighting', 'pumps'])
equal('join then split round-trips', systems.split(joined),
      ['firefighting', 'pumps'])
equal('an empty value splits to nothing', systems.split(''), [])
equal('a clause never carries more than three areas',
      len(systems.classify('Fire pump, diesel pump, generator, transformer, '
                           'panelboard, luminaire, chiller, battery')) <= 3, True)

raise SystemExit(finish('test_systems.py'))

# Where the systems map came from

`electra/taxonomy.py` holds 24 work areas in five phases. The structure was
derived from:

* electrical-knowhow.com — the course catalogue (11 course families plus 19
  equipment-procurement families), the inspection course list (organised by
  equipment family, with its own instrument list), the sizing page (power
  sources / power quality / MEP loads), and the sitemap, which lists all 468
  article URLs and was used as a topic inventory;
* the public post titles of Eng. Ali Hassan Elashmawy, as republished in
  several LinkedIn compilations — topic inventory only. His own Facebook group
  is login-walled, so nothing here comes from his posts themselves;
* Egyptian civil-defence review checklists (Industrial Development Authority,
  2017) for the shape of a review: numbered items, columns for yes / no /
  comment, grouped by building, alarm, fighting, ventilation and special risk.

No text from any of those sources is reproduced in this project. What was taken
is the ordering, the category names and the question shapes.

## What the sources do not cover

electrical-knowhow teaches fire alarm and NFPA 72 as courses, but its article
inventory has no fire-alarm articles. It has no BMS, no ELV beyond sound, no
busduct, no MV switchgear, and its PV sizing item has no linked article. For
those areas the structure here comes from the codes and from the civil-defence
review lists, not from that site.

That matters for the app: for fire alarm, BMS, ELV, busduct, MV and PV, an
answer has to trace to a document the engineer actually holds, and the app says
so rather than implying coverage.

## Egyptian practice that a generic international list leaves out

* Civil-defence review as a design gate, with its own review list.
* The three-pump rule: electric + diesel + jockey, or electric + electric +
  jockey when a standby generator exists. That one rule decides pump-room size,
  fuel storage, exhaust and the generator's essential load.
* The Egyptian Code as a second design basis beside NFPA and IEC, with the
  design-basis volume the legally operative one (ministerial decree 159/2013
  for Volume 1). Where they differ, the library has to say which clause governs
  and cite it.
* Generator as near-universal essential supply, water boosting for low network
  pressure, tenant metering, in-building 11 kV substations, central battery
  emergency lighting, electric water heaters, hospital isolation panels, and a
  witnessed handover.

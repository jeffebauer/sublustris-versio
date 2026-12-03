# Custom panels: makers and file prep (2 Dec 2026)

The owner's own research (done in another browser assistant, pasted into the session on 2 Dec 2026), kept here so later
sessions have it. Prices are that assistant's estimates from memory: check instant quotes before relying on them.

## Makers, for a run of 5-10
- **PCB fab (JLCPCB, PCBWay): the cheapest, and how most DIY Eurorack panels are made.** FR4 at 1.6 mm; outline and holes
  on the board-edge layer, artwork in solder mask, silkscreen and exposed copper (black mask, white silkscreen is the
  usual look; exposed copper with ENIG gives gold accents). Aluminium-core boards are possible (e.g. the EuroPi panel,
  https://www.pcbway.com/project/shareproject/EuroPi_Aluminium_Front_Panel_039daaaf.html), but their front is always
  masked. Estimate: roughly A$40-80 all-in for 10, shipping to Melbourne the biggest share; 5-board minimums.
- **Front Panel Express:** machined, anodised aluminium with engraving, designed in their Front Panel Designer (DXF
  import, not SVG). 10 % off 5-9 identical panels, 20 % off 10-19; ~5 business days; custom RAL colours $50-70 once.
  Estimate US$30-60 a 10HP panel before discounts, plus shipping from Seattle. https://www.frontpanelexpress.com/service
- **Laser-cut acrylic overlays (Ponoko or a local cutter):** Noise Engineering's own Versio overlays slip over the
  existing hardware without removing the knobs (https://noiseengineering.us/products/versio-panel-overlays/; an
  Australian retailer describes them as laser-cut impact acrylic with etched lettering). SVG upload with an instant
  quote: https://www.ponoko.com/pricing

## Before ordering
- One or two test panels first, fitted to a real Versio: jack, pot and LED holes measured with calipers, not taken from a
  drawing; 1.6 mm thickness against the jack and pot nuts' thread length.
- Trademark: say "for Versio" rather than using Noise Engineering's name or marks as the panel's, or ask them, if selling.

## From Figma to files
- Draw at 1 px = 1 mm: frame 128.5 high x ~50.3 wide (10HP is 50.8 nominal, cut slightly narrow). Outline all text.
- PCB route: export separate SVGs (outline and holes as strokes; silkscreen art as fills; optional mask openings), import
  into KiCad's PCB editor (File > Import > Graphics) onto Edge.Cuts, F.Silkscreen and F.Mask (drawing on F.Mask
  exposes copper; add F.Cu under it and order ENIG for gold), then plot Gerbers and drill files. svg2shenzhen (Inkscape)
  builds KiCad files from named SVG layers, handy for several variants.
- Laser route: upload the SVG with the cutter's colour code for cut and engrave lines.
- Front Panel Express: DXF outline and holes, engraving added in their tool.

The panel art already exists (the site's panel, 2 Nov 2026). The reply draft `dist/v1.0.86-modwiggler-diffuse-reply.txt`
says a PCB-fab run is being explored, a test panel first.

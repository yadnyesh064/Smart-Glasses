# Optics and the private display

![optics](../media/diagram_optics.png)

Concept: OLED -> small lens -> 45 degree beam splitter in front of one eye. You see the real world through the splitter plus the OLED image reflected into your eye.

Bench test (do this before printing):
1. Lens about 12 mm diameter, focal length 30-40 mm. Place the OLED slightly inside the focal length and adjust until text is sharp.
2. An image about 11 mm wide at 35 mm focal length spans roughly 18 degrees of view.
3. The reflection mirrors the image; fix with the U8g2 mirror/rotation options.
4. Expect indoor use; bright light washes it out.

Keeping the display private
- Clear lenses and a see-through splitter.
- The display faces the nose side, not forward.
- Matte black material (`light_trap_plate.stl`) stops light leaking forward through the splitter. Keep brightness low.
- A faint glint may still be visible up close. Test from the front in a dark room.
- Fully invisible, ordinary-looking-lens displays need waveguide optics, far beyond this budget.

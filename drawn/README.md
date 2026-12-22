Instar's body, drawn at real size at Lamport from its own model (`written/sim/instar.xml`) and the real size of every part it chose. The pictures are on https://instar.lamportrobotics.com/body and in `web/public/drawn/`.

`build.py` draws the parts inside at true size: motors, battery, computer, camera, and a frame that holds them. `shell.py` draws the outside: a faceted body on every link, plates, a cap on every joint, hands and feet. `shapes.py` is the small mesh library it uses. `render.py` poses, lights and photographs the result in Blender, and `finish.py` turns a render into the JPEG that is shown.

    python build.py && python shell.py
    blender -b -P render.py -- out/instar_body.glb out/meta.json out/instar_shell.obj out/render --final --views hero,front,side --pose stride --armor bone
    python finish.py out/render/hero.png out/final/step.jpg

The body on the first page of the site is the same drawing. `render.py --alive` photographs it once without its head, then the head at 43 angles of its neck, then the same 43 with the studio dark and only its lenses lit. `alive_pack.py` turns those into the pictures in `web/public/alive/`, and the page lays the head for the angle it wants over the body. It turns only left and right, because its neck has one motor.

    blender -b -P render.py -- out/instar_body.glb out/meta.json out/instar_shell.obj out/render --armor bone --alive out/alive
    python alive_pack.py out/alive ../web/public/alive

For film it also takes tall frames for a phone screen (`--views v_hero,v_head,v_legs --size 1350x2400`), the same frames with the studio dark (`--lit v_hero`), the body alone on a clear background (`--alpha`), and the camera travelling round it one picture per frame:

    blender -b -P render.py -- out/instar_body.glb out/meta.json out/instar_shell.obj out/moves --final --armor bone --pose stride --move m_legs,m_wake --samples 48

`sim_pack.py` packs the same drawing for the simulation page: one light mesh for every link and kind of surface, and the joints the page turns them about.

    blender -b -P sim_pack.py -- out/instar_body.glb out/meta.json out/instar_shell.obj ../web/src/sim

Needs CadQuery, NumPy, SciPy and Pillow, and Blender 5 for the pictures.

Where the real parts did not fit the model, the drawing moved them. Instar is carrying these into its model:

- the ankle axis is 75 mm above the floor, not 54.5 mm: the ankle motor is 92 mm across
- the feet are about 200 by 88 mm, not 160 by 70 mm
- the knee motor sits up in the thigh and turns the knee through a link
- the ankle roll motor sits in the calf and moves the foot through a rod at the heel
- hands with four fingers and a thumb take the place of the two-finger grippers. What drives the fingers is still to be chosen
- the waist motor sits above the two hip yaw motors, and the chest is about 150 mm deep

Three sizes are not confirmed yet: the battery, the 12 V converter, and the ankle motor with its driver fitted.

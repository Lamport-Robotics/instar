// What Claude is asked. Shared by the page on claude.ai and by server.mjs.
export const prompt = (W, H, hint) => `The image is a quick finger doodle, ${W}x${H} px. Work out what the person meant to draw, then redraw it as a finished cartoon toy that comes alive on their table.
${hint ? `The person says it is: ${JSON.stringify(hint)}. Trust that.` : ''}
Reply with only one JSON object:
{"name":"what it is, 1-3 lowercase words, no article","show":true,"move":"drive|hop|fly|swim|walk","facing":"right|left","parts":[{"motion":"none|spin|flap|swing|blink|bob","px":0,"py":0,"svg":"<path .../>"}]}
Rules
- All svg uses one coordinate system, viewBox 0 0 ${W} ${H}. Keep the doodle's pose, position, size and quirky proportions so it visibly becomes this drawing, but make it clean, charming and recognisable.
- Style: thick rounded ink outlines (#161514, about ${Math.round(Math.max(W, H) * .013)}px, stroke-linejoin round), saturated flat colours, a darker shade shape along the lower side, a light edge at top left, small white glints. Add depth: show a bit of top or far side in a darker tone. Add the few details that sell it (windows, lamps, door, eyes, stripes, scales).
- parts are painted first to last (back to front). Split off what should move: each wheel or propeller = "spin" with px,py at its exact centre (far-side wheels too, with visible spokes); wings and fins = "flap" with px,py on the joint; legs, arms, tail, ears = "swing" with px,py at the joint; eyes = "blink" with px,py at their centre. The main body is "none". 3 to 9 parts.
- svg is a fragment of path, circle, ellipse, rect, polygon, line and g only, with inline attributes. Single quotes for attributes. No text, no gradients, no ids, no background, no ground shadow.
- Pick move by what it is: vehicles drive, birds, planes and rockets fly, sea animals swim, people and legged animals walk, anything else hops.
- Keep all svg together under 5500 characters.
- name is an everyday thing. show says whether this drawing can hang in a public sketchbook: false if the doodle, the name or what the person says is sexual, hateful, insulting, a threat or a hate symbol, names a brand, a coin or a real person, or is writing (letters, words, numbers, a logo, a web address) and not a picture. Otherwise true.`;

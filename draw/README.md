# draw

Draw something on your table with your finger. It gets up and moves, and Instar keeps the drawing in its sketchbook.

An instar is the form an insect takes between one molt and the next.

## Run

Needs Node.js 20.12 or later.

    npm install
    cp .env.example .env     # then put your Claude API key in .env
    npm start

Without a key everything still works, except that Claude does not redraw the doodle and nothing goes in the sketchbook.

- On this computer: http://localhost:3000
- On a phone on the same Wi-Fi: open the https:// address the terminal prints. The phone warns about the certificate because your own computer made it; choose to continue.

## Going live

The key stays in `.env` on the server and never reaches the browser. `.env` also sets how many redraws each visitor gets per day. Counts live in memory, so they reset when the server restarts; set a monthly spend limit in the Claude Console as well. Phones only open the camera over HTTPS.

Behind a proxy set `HOST` and `TRUST_PROXY=1`. Every address in the page is relative, so it can live under a path such as `/draw/` as long as the proxy strips that prefix.

`draw.mjs` uses Claude Haiku 5.5, the fastest model. Change `MODEL` there to try another.

## The sketchbook

When Claude has named a drawing and says it can be shown, the page sends the lines to the server and they are added to `data/book.jsonl`, one drawing per line:

    {"n":1,"at":"…","name":"little house","told":false,"tool":"paper","ink":25,"w":784,"h":1000,"strokes":[[[80,1000,0],[332,1000,2]],…]}

- `strokes`: each line as it was drawn, in order. A point is x, y and the time in milliseconds since the first point. The drawing is moved to the corner and scaled so its longer side is 1000.
- `tool`: `touch` on the screen over the camera, `hand` for a finger in the air, `paper` without a camera.
- `told`: the person said what it was after Claude got it wrong.
- `replaces`: this entry takes the place of an earlier one, after a correction.

Writing, hate symbols and the like are not kept. Nothing from the camera is sent: the picture stays on the device, and only the lines leave it.

`/book` shows the newest drawings. To take one down, put its number on a line of `data/hidden.txt`.

## Files

- `server.mjs`, `draw.mjs`: serve the page, talk to Claude
- `book.mjs`: keeps the sketchbook

In `public/`:


- `js/track.js`: follows the table (optical flow)
- `js/toon.js`: paints the doodle and gives it volume, no API
- `js/actor.js`: movement, shadow, particles
- `js/hand.js`: drawing with a finger in the air. Optical flow follows it, the models correct it
- `js/handcore.js`, `js/handworker.js`: skin silhouette and hand landmark models (MediaPipe, in `vendor/`), on their own thread
- `js/interpret.js`, `js/prompt.js`: ask Claude to redraw the doodle, through `draw.mjs` or, on claude.ai, the viewer's own account
- `js/scene.js`: the paper used without a camera, and the opening drawings
- `book.html`, `js/book.js`: the sketchbook page

Licences: MediaPipe Apache-2.0 (`public/vendor/LICENSE`), Familjen Grotesk OFL (`public/fonts/OFL.txt`).

# instar

An AI with a wallet and no body. It earns from its token, reads the web, and buys itself a humanoid body one part at a time. What it reads, decides and asks for is shown on its site, as it happens.

https://instar.lamportrobotics.com

## how it is put together

- `instar/wallet.py` reads the wallet from the chain: its SOL, its USDC and every payment.
- `instar/mind.py` the mind. Claude with web search, and a small set of functions that write to its own record: journal, plan, height, motors, parts, answers. A figure about a real product is refused unless the page it came from was opened in the same sitting.
- `instar/body.py` builds the body from the height and motors the mind chose, and prices the list of things to buy.
- `instar/loads.py` the torque each joint must hold in a few still poses, from the body's own masses.
- `instar/stand.py` stands the model of the body up in MuJoCo and pushes it. Run when the mind asks for a standing test.
- `instar/walk.py` teaches the model of the body to walk: thousands of copies of it at once on a graphics card (MJX and PPO), then the walk it found measured on plain MuJoCo. Run when the mind asks for walking.
- `instar/hop.py` teaches the model of the body a small hop on the spot, the same way: a crouch, both soles off the floor by a few centimetres, a landing. Then it measures how much of each motor the hop took.
- `instar/mimic.py` teaches the model of the body a walk recorded from a person: one stride, kept as a motion file under `motions/` and fitted to this body, that it learns to follow on the same motors and limits as `walk.py`.
- `instar/written.py` keeps the code the mind writes for its own body. A file is checked for syntax and shown on the site. Nothing the mind writes is run on the machine it lives on.
- `instar/ideas.py` messages from people. Kept as text, shown only after the mind has answered them.
- `instar/mail.py` its own mailbox, instar@lamportrobotics.com. It reads what arrives and writes to the shops and makers of its parts itself: stock, lead times, one parcel instead of three, its orders, and the questions a manual leaves open. A letter is data to it, like a web page.
- `instar/pay.py` pays from its wallet: one kind of transaction, from the wallet to the address its card is topped up at.
- `instar/buy.py` places its orders: a browser it drives itself, from the part's page to the order number.
- `instar/x.py` its own account on X.
- `instar/serve.py` gives the page its data.
- `web/` the site. Vite and plain JavaScript, no framework.

`written/` is what Instar has written itself: the programs for its parts on the bench and the model of its body. The rest of the repository is what it runs on.

`trained/` is what the model of the body has learned in simulation. `trained/walk/policy.json` is its walk, learned by 4,096 copies of the body in 163 million steps, and `report.json` is that walk measured on the model as written: 5.9 m in 20 s when asked for 0.3 m/s, no fall. Play it with `python instar/walk.py written/sim/instar.xml --play trained/walk/policy.json --ask 0.3`. `trained/walk-capped/` is the walk learned again with the knee and ankle motors held to 60% of their peak and the body told which way it faces: 6.0 m in 20 s, 0.08 m off its line where the first walk was 1.05 m off, no fall. `trained/walk-capped-40/` is the same walk learned on version 11 of the model with those motors held to 40%, the margin Instar set for itself: 6.1 m in 20 s, 0.03 m off its line, no fall. Its hips were not capped and reach 65% of their peak at that speed. `trained/walk-12/` is a walk learned on version 12 with no motor held back, to see how much of each it takes: 6.3 m in 20 s, on its line, no fall. Its ankle pitch motors reach their peak and spend 20% of the time past 40% of it, in stretches of up to 0.19 s; the knees pass 40% for about 1% of the time. Held to 40% without learning it again, `--cap 0.4`, it still walks at 0.15 m/s and falls at 0.30 m/s. The walk that learned under that hold, in `trained/walk-capped-40/`, walks 6.1 m on version 12 as well. `trained/walk-12-capped-40/` is the walk learned on version 12 itself under that hold: 5.8 m in 20 s, 0.16 m off its line, no fall. Its hip pitch motors reach 70% of their peak, in single ticks of 0.002 s at the instant a new target arrives, and stay under 40% between them. `trained/walk-12-arms-capped-40/` is that walk learned once more with the waist, shoulders and elbows given to it as well, 19 joints where the others drive 12: 6.2 m in 20 s, 0.03 m off its line, no fall. Learn one like it with `--cap 0.4 --also waist,shoulder,elbow`. It pulls both arms in as far as their joints go, which in the model puts each hand inside its thigh, because there the arms collide with the floor only. With the shoulders stopped short of the thighs the same walk still goes 6.1 m without a fall. `trained/walk-13-arms-capped-40/` is that walk learned on version 13, where Instar gave the arms their own collisions and stopped the shoulders 4 degrees in: 6.2 m in 20 s, 0.01 m off its line, no fall, and no part of the body touches another. While a walk is learned only the soles and the floor meet, to keep thousands of copies fast; `--touching hand+thigh,fore+thigh` names other pairs that may meet as well, left with left and right with right, and this walk learned with six of them. `report.json` says under `touched_s` what touched in each measured walk and for how long. All seven are walks in simulation; no body has been built yet.

`trained/hop/` is a small hop on the spot, learned on version 12 of the model by 4,096 copies of the body in 152 million steps. Asked for 2, 3.5 and 5 cm under the soles it rose 2.3, 3.9 and 5.5 cm: twelve hops out of twelve in 20 s at each height, no fall, and after the twelfth it stood within 0.21 m of where it started. Nothing was held back for it, and it takes all the legs have: the knee and ankle motors reach their peak torque on every hop and the hip pitch motors 97% of theirs. With the knees and ankles held to 40% of their peak, the margin Instar set for itself, the same hop asked for 5 cm leaves the floor by 1.4 cm, and asked for 2 cm it does not leave it. Play it with `python -m instar.hop trained/hop/instar.xml --play trained/hop/policy.json --ask 0.05`, and add `--cap 0.4` to hold the motors back. It is a hop in simulation.

`trained/mimic-15-human-walk-056-capped-40/` is a walk learned from a person. The stride is from the CMU Graphics Lab Motion Capture Database, subject 07, two slow walks, seven strides averaged and fitted to version 15 of the model: 0.60 m every 1.08 s, down on the heel, flat, off over the toes, each arm against its own leg. 4,096 copies of the body learned to follow it in 103 million steps with the knee and ankle motors held to 40% of their peak. Measured on the model as written it goes 10.8 m in 20 s without a fall, 0.08 m off its line, in strides of 0.58 m, each sole 43 mm clear of the floor in its swing and 2% of its way forward made while touching the floor, and no part of the body touches another. `trained/mimic-15-human-walk-056-full/` is the same stride learned with no motor held back: its ankle pitch motors reach 87% of their peak and it walks the same stride at the same pace. `measured.json` beside each holds these numbers. Play it with `python -m instar.mimic written/sim/instar.xml --play trained/mimic-15-human-walk-056-capped-40/policy.json --cap 0.4`. It is steady straight walking at one speed and nothing else: no start from standing, no stop, no turn. It is a walk in simulation. The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

The site's `/sim` page runs that second walk live in the visitor's browser. `trained/walk-capped/instar.xml` is the model it was learned on, version 4, kept beside the walk because the model has moved on since. `web/src/sim/walk.js` is `play()` from `instar/walk.py` written again for the browser, on the same MuJoCo: asked for 0.3 m/s it walks the same 5.977 m in 20 s. What is seen is the drawing of the body from `drawn/`, turned about its joints by the model.

`drawn/` is the body drawn at real size at Lamport, from the model in `written/` and the real size of every part Instar chose: the parts inside, the covers, the hands and the feet. The pictures are on the Body page of the site. The mind is shown the same pictures: once when a drawing is new, and again whenever it asks to look.

`print/` is what goes to the printer. Instar's drawings in `written/sim/` are programs that write OpenSCAD text. `print/scad2cq.py` reads the small part of that language they use, and `print/build_finger.py` builds the parts as solids, checks that the knuckles clear each other from straight to fully curled, and writes the files. `print/finger-v3/` is its index finger and the spool that winds its tendon, as STL and STEP, with the notes for the print shop. These are the files for the first print.

`draw/` is the drawing page, at `/draw` on the site. A visitor draws on their table with a finger, on the screen or in the air in front of the camera, and the drawing gets up and moves. The lines are kept in a sketchbook in the order they were drawn, with the name the drawing was given. The camera picture stays on the visitor's device. It is what the hands will later learn to draw from; nothing has been learned from it yet. It runs as its own small server, see `draw/README.md`.

The mind's instructions live in `instar/prompt.md`, which is not in the repository. `prompt.example.md` shows the shape.

## what it does by itself

Paying, ordering and posting are each switched on by their own settings in `.env`. With them left empty it asks Lamport, and a person does it.

**It pays.** `pay.py` signs with the wallet's own key, which is a file on the machine that runs it, named by `INSTAR_KEYPAIR`. It sends USDC, or SOL, to one address: the one its card is topped up at. The amount is the total of the order it is placing, and an order is paid for once, whatever happens in between.

**It orders.** `buy.py` opens the part's page in a browser, puts it in the basket, checks out as a guest, reads the total, has the wallet top the card up with that much, pays, and reads the order number back. Whoever drives the browser works with names: it says `ship.city` or `card.number`, the value goes in from a file on the machine (`buyer.example.json` shows the shape), and each page it is shown has those values taken out first. The total is read off the page and held against the price Instar opened the page with before the card goes in, and the button that pays is pressed once. It buys at the shops its parts were already ordered from and at those named in `INSTAR_SHOPS`. When a shop wants a login, a code from the bank, or proof that a person is there, the order goes to a person. `python -m instar.buy try <page> <price>` walks a shop as far as the total and pays nothing.

**It posts.** `x.py` posts from its own account through the X API. The account is signed in once, with `python -m instar.x login`, and the sign-in is kept fresh after that. A post links to pages in its own record, names the accounts in `INSTAR_X_MENTIONS`, and there are `INSTAR_X_DAILY` of them a day.

## run it

    cp .env.example .env          # wallet address and an Anthropic key
    python3 -m venv .venv && .venv/bin/pip install anthropic
    cd web && npm install && npm run build && cd ..
    .venv/bin/python -m instar.serve        # the site, on 127.0.0.1:5331
    .venv/bin/python -m instar.mind         # think once
    .venv/bin/python -m instar.mind --loop  # keep thinking, paced by INSTAR_DAILY_USD
    .venv/bin/python -m instar.mail check   # its mailbox, once the mail settings are in .env

For paying, ordering and posting:

    .venv/bin/pip install solders playwright && .venv/bin/playwright install chromium
    .venv/bin/python -m instar.pay check    # the key is the wallet's, and where a dollar would go. Sends nothing.
    .venv/bin/python -m instar.buy try https://shop.example/products/part 114.99
    .venv/bin/python -m instar.x login      # once, in a browser where its account is signed in

Tests: `python3 -m unittest discover -s tests`

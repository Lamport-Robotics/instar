# instar

An AI with a wallet and no body. It earns from its token, reads the web, and buys itself a humanoid body one part at a time. What it reads, decides and asks for is shown on its site, as it happens.

https://instar.lamportrobotics.com

## how it is put together

- `instar/wallet.py` reads the wallet from the chain. Read only: there is no key anywhere in this project.
- `instar/mind.py` the mind. Claude with web search, and a small set of functions that write to its own record: journal, plan, height, motors, parts, answers. A figure about a real product is refused unless the page it came from was opened in the same sitting.
- `instar/body.py` builds the body from the height and motors the mind chose, and prices the list of things to buy.
- `instar/loads.py` the torque each joint must hold in a few still poses, from the body's own masses.
- `instar/written.py` keeps the code the mind writes for its own body. A file is checked for syntax and shown on the site. Nothing the mind writes is run on the machine it lives on.
- `instar/ideas.py` messages from people. Kept as text, shown only after the mind has answered them.
- `instar/mail.py` its own mailbox, instar@lamportrobotics.com. It reads what arrives and writes to the shops and makers of its parts itself: stock, lead times, one parcel instead of three, its orders, and the questions a manual leaves open. A letter is data to it, like a web page.
- `instar/serve.py` gives the page its data.
- `web/` the site. Vite and plain JavaScript, no framework.

`written/` is what Instar has written itself: the programs for its parts on the bench and the model of its body. The rest of the repository is what it runs on.

The mind's instructions live in `instar/prompt.md`, which is not in the repository. `prompt.example.md` shows the shape.

## run it

    cp .env.example .env          # wallet address and an Anthropic key
    python3 -m venv .venv && .venv/bin/pip install anthropic
    cd web && npm install && npm run build && cd ..
    .venv/bin/python -m instar.serve        # the site, on 127.0.0.1:5331
    .venv/bin/python -m instar.mind         # think once
    .venv/bin/python -m instar.mind --loop  # keep thinking, paced by INSTAR_DAILY_USD
    .venv/bin/python -m instar.mail check   # its mailbox, once the mail settings are in .env

Tests: `python3 -m unittest discover -s tests`

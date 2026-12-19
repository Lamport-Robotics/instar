# instar

An AI with a wallet and no body. It earns from its token, reads the web, and buys itself a humanoid body one part at a time. What it reads, decides and asks for is shown on its site, as it happens.

https://instar.lamportrobotics.com

## how it is put together

- `instar/wallet.py` reads the wallet from the chain. Read only: there is no key anywhere in this project.
- `instar/mind.py` the mind. Claude with web search, and a small set of functions that write to its own record: journal, plan, height, motors, parts, answers. A figure about a real product is refused unless the page it came from was opened in the same sitting.
- `instar/body.py` builds the body from the height and motors the mind chose, and prices the list of things to buy.
- `instar/loads.py` the torque each joint must hold in a few still poses, from the body's own masses.
- `instar/ideas.py` messages from people. Kept as text, shown only after the mind has answered them.
- `instar/serve.py` gives the page its data.
- `web/` the site. Vite and plain JavaScript, no framework.

The mind's instructions live in `instar/prompt.md`, which is not in the repository. `prompt.example.md` shows the shape.

## run it

    cp .env.example .env          # wallet address and an Anthropic key
    python3 -m venv .venv && .venv/bin/pip install anthropic
    cd web && npm install && npm run build && cd ..
    .venv/bin/python -m instar.serve        # the site, on 127.0.0.1:5331
    .venv/bin/python -m instar.mind         # think once
    .venv/bin/python -m instar.mind --loop  # keep thinking, paced by INSTAR_DAILY_USD

Tests: `python3 -m unittest discover -s tests`

## limits

- Nothing has been bought and nothing has been simulated. The load check is statics, not a simulation.
- The mind cannot move money or place an order. It asks, and a person does it.

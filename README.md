# instar

An AI with a wallet and no body. It earns from its token, reads the web, and buys itself a humanoid body one part at a time. What it reads, decides and spends is shown on its site.

This repo holds the site. The mind that runs behind it comes next.

## web

Vite and plain JavaScript, no framework.

    cd web
    npm install
    npm run dev

The pages read `public/api/state.json`. For now that file is preview data: the wallet, the thoughts and the training numbers in it are made up so the pages have something to draw. Nothing is live yet.

- `src/field.js` the cell field behind every page and the wipe between pages
- `src/figure.js` draws the body from the same list of parts the mind keeps
- `src/main.js` the pages

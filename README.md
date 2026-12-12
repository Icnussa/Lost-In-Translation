# Lost in Translation

A party game. A visitor says a sentence in their country's language, and the Detectives work together to guess the country. One player is secretly the Imposter, who knows the answer and tries to lead everyone astray.

- **Online:** everyone joins a room with a 4-letter code on their own phone.
- **One phone:** pass a single phone around.

## Files

| File | What it does |
|---|---|
| `server.js` | Serves the game and connects phones in the same room |
| `public/index.html` | The whole game (screens, rules, countries, scoring) |
| `public/phrases.js` | The visitor's sentences, already translated into every language |
| `render.yaml` | Tells Render how to run it |
| `package.json` | Lists the one thing the server needs (`ws`) |

## Put it on GitHub

1. Create a new repository on github.com (for example `lost-in-translation`).
2. Upload everything in this folder, keeping the `public` folder as it is. Don't upload `node_modules` if you have one.

## Put it on Render

1. Sign in to render.com with your GitHub account.
2. Click **New > Web Service** and pick the repository.
3. Use these settings if Render doesn't fill them in from `render.yaml`:
   - **Runtime:** Node
   - **Build command:** `npm install`
   - **Start command:** `node server.js`
   - **Plan:** Free
4. Click **Create Web Service**. After a minute or two you get a web address like `https://lost-in-translation-89zl.onrender.com`. That's the link to send people.

Every time you change a file on GitHub, Render updates the game by itself.

## Natural voices (recommended)

Phones' built-in voices can sound robotic, and iPhones don't let websites use their better voices. `make_voices.py` records every sentence for every country with natural voices and local accents, and the game plays those recordings automatically.

1. `pip install edge-tts`
2. `python make_voices.py` (takes 5 to 10 minutes and creates `public/audio`)
3. Upload the `public/audio` folder to the repo.

Any country without a recording falls back to the phone's voice.

## Good to know

- **Free plan sleep:** on Render's free plan, the server goes to sleep after 15 minutes with nobody playing. The first person to open it waits about a minute while it wakes up.
- **Voices:** the visitor speaks with the host phone's built-in voices. If that phone has no voice for a language, those countries are skipped automatically.
- **Adding sentences:** add a line to `SENTENCES` in `public/phrases.js`, and the same sentence (in the same position) to each language's list, before its last two items ("count to five" and "thank you").
- **Run it on your own computer:** `npm install`, then `npm start`, then open http://localhost:3000.

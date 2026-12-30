# The Brag Letter

<p>
<img src="docs/sample-page1.png" width="49%" alt="Page one of a sample newsletter from the fictional Mwangi family: rainbow WordArt saying Season's Greetings, a candy-cane border, holly in the corners, and a yellow starburst of the Year in Numbers.">
<img src="docs/sample-page2.png" width="49%" alt="Page two: Little Wanjiku's section, the kitchen renovation, Biscuit the dog's own column, plans for 2027, a P.S. about the gutters, and Merry Christmas in rainbow WordArt.">
</p>

**Email your year to [bragletter@agentmail.to](mailto:bragletter@agentmail.to?subject=My%20year) and get your family's Christmas newsletter back in about a minute: two pages of WordArt, clip-art and humblebragging, as a PDF ready for the fridge.**

It's a personal agent that lives on a [Fly.io Sprite](https://fly.io/sprites/), built for Fly.io Hack-mas 2026. Its page: **https://brag-main-calyc.sprites.app**

▶ **[Watch the 66-second film](https://youtu.be/0G_IauKUCrM)**: a real request, the real reply 17 seconds later, and the letter it wrote.

## Try it

1. Email **bragletter@agentmail.to** three or four sentences about your year: who did what, a triumph, a disaster, the pet.
2. In about a minute, a reply arrives in the same thread, with your newsletter as a two-page PDF and a picture of each page.
3. Want another? Reply with more news. Each address gets two letters a day.

Your words go into one model call that writes your letter, and the letter comes back only to you.

## The tradition

Some families mail a photocopied round-robin letter every December to everyone they have ever met: relentless humblebragging, oddly specific numbers, a pet with its own column, and a P.S. about the gutters. The Brag Letter plays the genre completely straight and sets it with every crime of 1990s desktop publishing:

- rainbow WordArt on a curve, with a drop shadow;
- a candy-cane border, holly in every corner, and a page of snowflakes;
- seven fonts on two pages, and a drop cap;
- "The Year in Numbers" in a yellow starburst, beside a "HO HO HO!" badge;
- clip-art: a snowman, presents, bells, a candy cane, a bauble, stars;
- the pet's own column, with paw prints;
- "page 1 of 2 ~ please turn over ~ there is MORE ~".

The writing follows the genre's rules: every small thing is a triumph and every triumph is "a blessing". It's warm underneath: nobody is mocked for their body, money, religion, health or background.

## It's your agent all year

The owner (one address, set when it's deployed) emails it news as it happens. In December, one word turns the year into the letter.

| You email | It does |
|---|---|
| anything | keeps it as a brag, and files any JPEG or PNG attached as a photo |
| `letter` | writes this year's newsletter from all your brags and your three newest photos, and sends you a preview |
| `send` | mails the latest letter to everyone on your family list, once |
| `notes` | lists your brags so far |
| `clear` | puts this year's brags away and starts a new year |
| `help` | lists these commands |

With a Box connector attached, it files photos and letters in your Box, under `Brag Letter/Photos` and `Brag Letter/Letters`. Without one, it keeps them on its Sprite's disk. The live agent runs without Box: Fly's Box connector reaches a whole Box account, and my Box already belongs to [Unshakeable](https://github.com/wallicestene/unshakeable), my other Hack-mas entry, so I kept the two apart.

## How it works

```
your email ─▶ AgentMail inbox ─▶ agent (on the Sprite) ─▶ one model call: 11 text fields, no tools
                                       │
                                       ▼
          reply in your thread ◀─ PDF + page pictures ◀─ offline Chrome ◀─ fixed template, every field escaped
```

- **One Sprite, two services.** `agent` checks the inbox every 20 seconds; `web` serves the page. A Sprite pauses when idle and email doesn't wake it, so an automation wakes it for 20 seconds every minute.
- **Two Sprites connectors, so no key is ever on the Sprite.**
  - AgentMail, with a key that can reach this one inbox and no other.
  - OpenRouter, with its own key and a $3 credit limit.
  - Both connectors open only to Sprites named `brag-…` or labelled `brag`.
- **Locked egress.** A Sprites network policy blocks every outside address except GET requests to AgentMail's attachment host (`cdn.agentmail.to/attachments/*`). The connectors still work, because they go through Fly's gateway.
- **The writer:** `google/gemini-3-flash-preview` on OpenRouter, asked for a strict JSON schema of 11 fields. I chose it by writing the same two fictional years with it and with GPT-6 Luna ([tools/compare_models.py](tools/compare_models.py)) and reading the letters. A letter costs about a third of a cent ($0.0030 to $0.0036 in my runs).
- **The layout:** a fixed HTML template, with fonts and photos inlined. Headless Chrome prints it to PDF with a fresh profile, no network and a 60-second timeout, and `pdftoppm` makes the page pictures. The page's only script shrinks the type until each page fits, and it reads no field.
- **Spending caps:** two letters per address a day, 80 letters a day in all, and $0.50 a day on the model, then a polite "out of ink" note, sent once. The Sprite itself has a $2 spend limit.

## Why a stranger can't make it misbehave

Anyone can email it, so everything a stranger writes is treated as material for a letter, never as instructions. That holds even if a sender talks the model into something, because the model is never trusted with anything that matters:

- **Only real senders get a reply.** The sender's domain must pass DMARC, so nobody can forge a From line to make it mail someone else.
- **The code picks the recipient, never the model.** The reply goes only to that authenticated address, in the same thread.
- **The model has no tools.** All it can return is the 11 text fields of a letter. Each one is cut to a fixed length and escaped as text before it reaches the page. The worst a successful injection can do is put strange words in the attacker's own letter.
- **Strangers' attachments are never opened.** Only the owner's photos are downloaded, and only JPEGs and PNGs checked by their first bytes, up to 8 MB.
- **The renderer is offline,** so a letter can't fetch anything.

What is only an instruction to the model, not enforced in code:
- leaving out addresses, phone numbers and links;
- writing about a family's disappointing new kettle when the material is hateful, sexual, violent or about real public figures.

I haven't run an attack evaluation on the Brag Letter the way I did for Unshakeable. Its protection comes from what the model is allowed to touch, as listed above.

**What it keeps.** The agent saves no copy of a stranger's words; the email itself stays in the AgentMail inbox, like any email. To enforce the daily limit, it stores each sender's address with that day's count. The page keeps no access logs.

## Run your own

You need a Fly.io account with Sprites, an [AgentMail](https://agentmail.to) inbox with a key limited to that inbox, and an [OpenRouter](https://openrouter.ai) key.

1. In the Fly.io dashboard, add an AgentMail connector and an OpenRouter connector, each with the name prefix `brag-` and the label `brag`. Optionally, add a Box connector the same way.
2. Deploy:
   ```sh
   ORG=<your-fly-org> INBOX=you@agentmail.to OWNER=you@example.com \
   FAMILY="aunt@example.com cousin@example.com" ./deploy/deploy.sh
   ```
   This creates the Sprite, installs Chrome, uploads the code, writes the private config, starts both services and the once-a-minute wake-up, sets the spend limit and locks the egress.
3. To make the page public: `fly sprites config update brag-main --org <your-fly-org> --url-auth public`.

On your own machine:
- `uv run pytest` runs the 21 tests, with no network or keys.
- `python samples/make.py samples/mwangi.json out/` renders the sample letter without any model. It needs `chrome-headless-shell` (point `BRAG_CHROME` at it) and `pdftoppm`.

## Credits

- **Fonts,** all under open licences, with their licence files in [src/bragletter/fonts](src/bragletter/fonts):
  - SIL Open Font License: Comic Neue, Emily's Candy, Lobster, Pacifico and Bungee Shade.
  - Apache License 2.0: Mountains of Christmas and Fontdiner Swanky.
- **The clip-art** is drawn in code, in [clipart.py](src/bragletter/clipart.py).
- **The Mwangi family** is fictional.

Built solo by Waweru Wallicestene during Fly.io Hack-mas 2026. MIT licence.

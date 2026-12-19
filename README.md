# arth.click

My links and projects on one page, in English and Brazilian Portuguese.

## Editing the site

Everything on the page comes from three files in [`content/`](content):

| File | What it holds |
| --- | --- |
| [`links.yaml`](content/links.yaml) | The link buttons |
| [`projects.yaml`](content/projects.yaml) | The project cards |
| [`site.yaml`](content/site.yaml) | Name, bio and accent colour |

Edit them here on GitHub or on your computer. Items appear in file order, so move an entry to reorder it and delete it to remove it. On wide screens the first link is the big one. Pushing to `main` publishes the change.

**Add a link** in `links.yaml`:

```yaml
- label: LinkedIn
  url: https://www.linkedin.com/in/example
```

**Add a project** in `projects.yaml`:

```yaml
- title: My project
  url: https://example.itch.io/my-project
  source: itch.io
  description:
    en: What it is, in a sentence or two.
    pt: O que é, em uma ou duas frases.
  # Everything below is optional.
  image:
    file: my-project.png # put the file in content/images
    alt:
      en: What the image shows
      pt: O que a imagem mostra
  tags: [Game, Godot]
  status:
    en: In development
    pt: Em desenvolvimento
```

Images are cropped to twice as wide as they are tall, keeping the top. Without an image, the card shows the first letter of the title as a capital.

If a text contains a colon followed by a space, put the whole text in quotes.

If something is wrong, such as a missing translation, the publish stops and the live site stays as it was. The failed run in the **Actions** tab lists what to fix.

The picture shown when the site is shared on socials is `template/social.png`. It contains the name and the accent colour, so replace it if either changes.

## Previewing on your computer

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python build.py
.venv/bin/python -m http.server -d _site
```

Then open <http://localhost:8000>. Run `build.py` again after each edit.

To run the tests, install the test browser once with `.venv/bin/playwright install --only-shell chromium`, then run `.venv/bin/pytest`.

## Credits

The fonts are [Press Start 2P](https://fonts.google.com/specimen/Press+Start+2P) and [VT323](https://fonts.google.com/specimen/VT323), both under the SIL Open Font License. The licences are in `template/fonts/`.

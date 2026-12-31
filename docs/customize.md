# Customize and translate

After any change, run `./kirothon check` and look at it with `./kirothon demo`.

## The rubric

Each criterion in `event.yaml` has a `weight` (all of them add up to 100) and is scored from 1 to 5. A project with 5 in everything gets 100 points.

- **`judged_by: both`**: the AI suggests a score and the jury decides in the final.
- **`judged_by: jury`**: only people score it. Use it for what a repo cannot show, such as the pitch.
- **`guide`** is shown to teams, to the jury and to the AI. Write what a good project does, in terms that can be verified in a repo.
- **`caps`** are hard limits without AI. For example, without a `specs` folder this criterion gets at most 2:

  ```yaml
  caps:
    - missing: "specs/**"
      max_score: 2
  ```

Ties are broken by the first criterion, then by the second, and so on, and finally by the earliest submission. Do not change the rubric once the jury has started.

[`examples/kirothon.yaml`](../examples/kirothon.yaml) is a complete event where teams must show how they used an AI editor.

## Without a first cut, or without AI

- `finalists: 0` sends every team to the jury.
- `evaluator.enabled: false` turns the AI off, and also sends every team to the jury.

## Colors and logo

Set `theme.primary`, `theme.accent` and `theme.logo` in `event.yaml`. Put the logo in `web/public/`. The primary color goes behind white text and the accent goes behind dark text, so `check` rejects colors that would be hard to read. The tab icon is `web/public/favicon.svg`.

## Add a language

1. Copy `locales/en.json` to `locales/pt.json`, using the ISO code of the language.
2. Translate the values. Keep the keys and the parts in braces, such as `{team}`.
3. Add the code to `event.languages`, and that language to the texts in `event.yaml`.

`event.default_language` is the language of `/`, of the emails and of the AI reports. Right-to-left languages get the right direction, but nobody has reviewed the design in them yet.

## Change the pages

| To change | Edit |
| --- | --- |
| Content of a page | `web/src/components/` |
| Header and footer | `web/src/layouts/Base.astro` |
| Design | `web/src/styles/base.css` |
| Staff panel | `web/src/scripts/staff.ts` |

To see changes as you save, run `./kirothon demo` in one terminal and `npm run dev` inside `web/` in another. Then open http://localhost:3000.

The site's security policy blocks inline scripts and styles, and anything from other domains, including fonts and analytics. If you need one, allow it in `infra/web.tf` and in `cli/demo.py`.

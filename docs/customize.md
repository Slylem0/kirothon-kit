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

To use another AI, or your own computer, see [AI reviewer](evaluator.md#choose-where-it-runs).

## Colors, mascot and logo

These are in `theme`, in `event.yaml`. Put the image files in `web/public/`.

- **`primary`** fills the top of the home page and goes behind white text. **`accent`** goes behind black text. `check` rejects colors that would be hard to read.
- **`mascot`** is the image that crosses the title when the page opens, welcomes the staff on the sign-in page and runs to the panel with them. It is also the tab icon. A square SVG whose background is your primary color works best, because the square disappears. With `mascot: ""` there is no character, and the tab icon is `web/public/favicon.svg`.
- **Dark mode** needs no settings. The website follows the device, and a button in the header changes it. It uses your same two colors, and lightens them where they would be hard to read on black.
- **`logo`** goes in the header, in place of the event name.

**The Kiro ghost is not included in the MIT license.** Ask the Kiro team before you use it in your event, or change the mascot. See [`kiro.LICENSE.txt`](../web/public/kiro.LICENSE.txt).

The design has one idea: width means something. A criterion is as wide as its weight, and first place is wider than third. The letters use [Anybody](https://github.com/Etcetera-Type-Co/Anybody), a typeface that stretches.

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
| Design | `web/src/styles/base.css`, and `web/src/styles/staff.css` for the staff panel. Colors and sizes that depend on your event are in `web/src/pages/theme.css.ts` |
| Animation of the title | `web/src/scripts/title.ts` |
| Staff panel | `web/src/scripts/staff/`, with one file per tab. `judging.ts` is the jury's scoring screen |

To see changes as you save, run `./kirothon demo` in one terminal and `npm run dev` inside `web/` in another. Then open http://localhost:3000.

The site's security policy blocks inline scripts and styles, and anything from other domains, including fonts and analytics. If you need one, allow it in `infra/web.tf` and in `cli/demo.py`.

---
name: interface-craft
description: Design judgment for user interfaces that look deliberately made instead of generated. Use when building or restyling a page, screen, component, dashboard, landing page, form, or email, when the user asks to make something look better, more professional, modern, polished, or less generic, when reviewing UI for visual quality, and whenever you are about to reach for a purple gradient, a centered hero with three feature cards, or emoji as icons. Reads the product's existing design language first, commits to one visual direction, builds hierarchy with spacing, type, and restrained color, designs every state (empty, loading, error, long content, small screens), writes interface text like a person, checks contrast and keyboard use, and looks at the rendered result before calling it done.
license: MIT
metadata:
  category: craft
  version: "1.3.1"
---

# Interface Craft

Generated interfaces are easy to spot because every decision in them was left at the default: the most common layout, the most common gradient, the most common card, the most common sentence. No single choice is wrong. Together they say that nobody chose.

A professional interface is the opposite: a small number of decisions made for this product and then applied without exception. That is a matter of procedure more than talent, and the procedure is below.

## Step 1: Read what the product already looks like

Before writing a style, find the design language that exists:

- Tokens and theme: CSS variables, the Tailwind config, a theme file, a design-system package.
- The component library in use, and how existing screens compose it.
- Two or three finished screens, for spacing, density, type sizes, and tone of voice.

If a system exists, the job is to use it well. "Make it look better" almost never means new colors and new components; it means the hierarchy, spacing, and states that the existing system already supports and the screen doesn't use. Introduce a new token or component only when nothing existing fits, and say that you did.

Keep the restyle inside the request. Improving one screen is not permission to redesign the navigation.

## Step 2: Commit to one direction

When there is no system, or the user wants a new look, decide the direction before any markup. Write one sentence: who uses this, for what, and what it should feel like ("a dense tool for operators who live in it all day" and "a calm page that explains one product to a first-time visitor" lead to opposite designs).

Then fix a handful of values, as tokens, and use nothing outside them:

| Decision | Choose |
|---|---|
| Type | One family (two at most: one for text, one for display or code); four to six sizes; two or three weights |
| Color | A neutral ramp for nearly everything, **one** accent, and status colors used only for status |
| Space | One scale (for example 4, 8, 12, 16, 24, 32, 48, 64) and no values between its steps |
| Shape | One corner radius for controls, one for containers; one border color; one or two shadow levels |
| Density | Compact, regular, or roomy, chosen for the user from the sentence above |

A direction is only real if it rules things out. If any component could appear in any other product unchanged, the direction hasn't been applied yet.

## Step 3: Build the hierarchy

Each screen has one most important thing, a few supporting things, and the rest. The reader should be able to tell which is which with their eyes half closed.

- **Use the weakest tool that works.** Space first, then size, then weight, then color. Making everything bold or colorful removes the hierarchy it was meant to create.
- **Group by distance.** Related items sit close; unrelated groups get clearly more space. Tight inside a group, generous between groups. Most "needs a card" problems are spacing problems.
- **Align to few edges.** Text is left-aligned (right-aligned in right-to-left languages). Centering is for short, isolated things: a headline, an empty state.
- **Keep lines readable.** Body text runs about 45 to 75 characters per line.
- **One primary action per view.** One filled button; the others are quieter.

## What makes an interface look generated

| The tell | Why it reads as generated | Instead |
|---|---|---|
| Purple-to-blue gradients on backgrounds, buttons, or headline text | The default "modern" look, unrelated to any brand | One flat accent taken from the brand; a gradient only if the brand already has one |
| Everything centered | No structure had to be decided | A grid with left-aligned content and a clear reading order |
| Hero, three icon cards, call-to-action band | A template filled in, whatever the product is | Order the page by what this visitor needs to know first |
| Cards inside cards; border, shadow, and radius on everything | Containers standing in for spacing | Separate groups with space; pick one separator; keep shadows for things that float |
| Emoji as icons | Nothing had to be designed or installed | One icon set at one stroke weight, or no icons |
| Large, identical rounded corners and soft shadows everywhere | Default component styling | The two radii from Step 2, applied without exception |
| Many font sizes; every heading large and bold | Sizes picked per element | The size scale; most text at one or two sizes |
| Several accent colors, colored tiles for decoration | Color used to fill space | Color that means something: action, status, selection |
| Glow, blur, glass, and animation on everything | Effects in place of design | Motion only for a change of state, short (150 to 250 ms), and off under reduced-motion settings |
| "Welcome to your dashboard!", "Unlock the power of", "seamlessly" | Text that could describe any product | Say what this thing does, with specifics, in the user's words |
| "John Doe", lorem ipsum, round numbers | Never tried with real content | Realistic data, including the long name and the awkward number |
| Stat tiles and charts with nothing to tell | A dashboard-shaped decoration | Show a number only if someone would act on it |
| Pale gray text on a slightly less pale background | Looks refined, can't be read | Meet the contrast floor in Step 6 |

## Step 4: Design every state

The happy path with perfect data is one state of many, and the others are where an interface feels unfinished. For each view, cover:

- **Empty**: no data yet. Say what goes here and offer the first action.
- **Loading**: a placeholder with the shape of the content, so nothing jumps when it arrives.
- **Error**: what happened and what the user can do (see `fail-loudly`).
- **Awkward content**: a very long name, a missing image, zero items, ten thousand items, a number with many digits.
- **Small and large screens**: check a phone width and a wide monitor, not only the laptop in between.
- **Interactive states**: hover, focus, pressed, disabled, selected, for every control.
- **Dark mode**, if the product has one.

If the logic behind these states is a tangle of booleans, fix that first (see `state-machine-hunter`); a state the code can't represent cleanly won't get a clean screen.

## Step 5: Write the words like a person

- Buttons name the action: "Save changes", "Delete project", not "Submit" or "OK".
- One name per concept across the product. If it is a "workspace" on one screen, it is not a "team" on the next.
- Sentence case, no exclamation marks, no marketing adjectives.
- Errors and empty states say what to do next.
- Format numbers, dates, and currency for the user's locale.
- For right-to-left languages, use logical properties (`margin-inline-start`, `text-align: start`) so the layout mirrors correctly, and check a screen in that language.

## Step 6: The accessibility floor

This is the minimum, and it also makes interfaces look more deliberate.

- **Contrast**: 4.5:1 for body text, 3:1 for large text and for the borders and icons of controls.
- **Keyboard**: every control reachable and usable by keyboard, with a focus ring you can see.
- **Targets**: at least 24 by 24 CSS pixels; around 44 for touch.
- **Semantics**: real buttons, links, headings in order, and a label for every input.
- **Not color alone**: status also has an icon or text.
- **Motion**: honor `prefers-reduced-motion`.

## Step 7: Look at it

You can't judge an interface from its source. Render it, take screenshots at a phone width and a desktop width, and review what you see, not what you meant. [references/visual-review.md](references/visual-review.md) is the checklist for that pass, plus starter scales if the project has none. Fix what you find and look again; two or three rounds is normal.

If you can't render it (no browser tool, the app won't start), say so plainly. "Styled but not visually checked" is an honest status; "looks great" is not (see `evidence-before-claims`).

## Report

```markdown
## Interface: <screen or component>

**Direction:** dense operator tool; existing tokens only, no new colors.
**Changed:** hierarchy of the header (one primary action), table spacing on the scale, empty and error states added.
**Checked visually:** 390px and 1440px, light and dark. Screenshots attached.
**Not checked:** right-to-left layout; real data above 500 rows.
**New tokens or components:** none.
```

# Visual review checklist and starter scales

Use the checklist in Step 7, with a screenshot in front of you. Use the starter scales in Step 2 only when the project has no tokens of its own; an existing design system always wins.

## Contents

1. The review pass
2. Starter scales
3. Taking the screenshots

## 1. The review pass

Go through in this order. The early items affect everything after them, so fix them first.

**Structure**

- [ ] Within three seconds, is it clear what this screen is for and what to do first?
- [ ] Is there exactly one primary action?
- [ ] With your eyes half closed, do the groups still read as groups?
- [ ] Does anything sit in a box that would be fine without one?

**Spacing and alignment**

- [ ] Is every gap a step on the spacing scale?
- [ ] Is space inside a group smaller than space between groups, everywhere?
- [ ] Do left edges line up down the page? Count the distinct left edges; more than three or four is a sign.
- [ ] Is anything touching the edge of its container or the viewport?

**Type**

- [ ] How many font sizes are on screen? More than five or six needs a reason.
- [ ] Is body text at least 14 to 16 px, with a line height around 1.4 to 1.6?
- [ ] Are any lines of running text longer than about 75 characters?
- [ ] Do numbers in tables line up (tabular figures, right-aligned)?

**Color**

- [ ] Cover the accent color with your hand: is the screen still organized? It should be.
- [ ] Does each color mean one thing everywhere?
- [ ] Does text meet 4.5:1 against its background, including on hover and in disabled-looking states that are still readable content?

**Consistency**

- [ ] Do all controls of one kind share height, radius, and padding?
- [ ] One icon set, one stroke weight, one size per context?
- [ ] Does the same concept have the same name everywhere on the screen?

**States and content**

- [ ] Empty, loading, and error states exist and were looked at, not just written.
- [ ] The longest realistic name and the largest realistic number fit.
- [ ] At phone width nothing overflows sideways, and tap targets are large enough.
- [ ] Focus is visible when tabbing through.

**The generated look**

- [ ] If the logo were swapped for another product's, would anything look out of place? If nothing would, the direction from Step 2 hasn't been applied.

## 2. Starter scales

A neutral starting point. Adjust to the direction; keep the idea of a small fixed set.

| Token | Values |
|---|---|
| Spacing (px) | 4, 8, 12, 16, 24, 32, 48, 64, 96 |
| Font size (px) | 12, 14, 16, 20, 24, 32 (add 48 for a display headline) |
| Font weight | 400 for text, 500 or 600 for emphasis and headings |
| Line height | 1.5 for body, 1.2 to 1.3 for headings |
| Radius (px) | 6 for controls, 10 or 12 for containers |
| Border | 1 px, one neutral color |
| Shadow | None for content in the page; one soft level for menus and popovers; one stronger level for dialogs |
| Motion | 150 ms for small changes, 250 ms for larger ones; ease-out for entering, ease-in for leaving |
| Neutrals | Nine to eleven steps from background to text, slightly tinted toward the accent so they don't look dead gray |
| Accent | One hue, with a hover step and a subtle background step |
| Breakpoints (px) | 640, 768, 1024, 1280 |

For dark mode, don't invert. Use a dark gray background, not pure black, lower the saturation of the accent, and show elevation with lighter surfaces, since shadows barely show.

## 3. Taking the screenshots

- Two widths at least: about 390 px and about 1440 px.
- Each state you built: default, empty, loading, error.
- Full page, not only the first viewport, so spacing lower down is checked too.
- With realistic data loaded. A screen that looks balanced with three rows can fall apart with thirty.
- Compare before and after side by side when restyling, so regressions in parts you didn't mean to touch are visible.

---
name: "DISCO"
description: "Sequoia Analytics Audio Intelligence — signal orange on black operational interface"
colors:
  black: "#050605"
  panel: "#0E0B07"
  rust: "#3C2311"
  orange-dim: "#8A4C23"
  orange-mid: "#C76C30"
  orange: "#FF8A3D"
  text: "#F2E6DA"
  muted: "#A08670"
  warning: "#E0A030"
  error: "#E5484D"
typography:
  display:
    fontFamily: "Michroma, sans-serif"
    fontWeight: 400
    letterSpacing: "0.18em"
  body:
    fontFamily: "Chakra Petch, system-ui, sans-serif"
    fontWeight: 400
  label:
    fontFamily: "Chakra Petch, system-ui, sans-serif"
    fontWeight: 600
    letterSpacing: "0.14em"
rounded:
  none: "0"
spacing:
  sm: "0.5rem"
  md: "1rem"
components:
  button-outlined:
    backgroundColor: "transparent"
    textColor: "{colors.orange}"
    rounded: "{rounded.none}"
    padding: "0.5rem 1rem"
  button-outlined-hover:
    backgroundColor: "{colors.orange}"
    textColor: "{colors.black}"
  button-primary:
    backgroundColor: "{colors.orange}"
    textColor: "{colors.black}"
    rounded: "{rounded.none}"
    padding: "0.5rem 1rem"
  button-primary-hover:
    backgroundColor: "#FFA366"
    textColor: "{colors.black}"
  input:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.text}"
    rounded: "{rounded.none}"
  metric:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.orange}"
    rounded: "{rounded.none}"
    padding: "0.8rem 1rem"
---

# Design System: DISCO

## Overview

**Creative North Star: "The Signal Station"**

DISCO looks like a covert listening post tuned to a frequency no one else monitors. The interface is built from the same visual DNA as its logo: signal orange (#FF8A3D) burning against near-total black (#050605), with rust-colored borders drawn from the crosshair reticle. Every surface reads as an instrument panel — dark, precise, purpose-built for the operator who already knows what the readouts mean.

The aesthetic is military-operational, not decorative. Typography is wide-tracked and uppercase (Michroma for designations, Chakra Petch for data), buttons are squared-off and outlined like selector switches, and panels emerge through tonal layering rather than shadows. The triple-stripe motif from the logo — three horizontal bars at decreasing opacity — is the system's signature divider.

This is not a consumer music app. It is not a generic dashboard. There are no rounded corners, no friendly gradients, no album art grids. The orange is a signal, not a decoration — it marks what matters, confirms what succeeded, and identifies what needs attention.

**Key Characteristics:**
- Signal-orange accent on near-black ground, with rust borders and warm off-white text
- Zero border-radius throughout — every element is squared off
- Flat elevation through tonal layering (black → panel), never shadows
- All-uppercase headings and labels with wide letter-spacing
- Operational voice: status indicators, not illustrations; classification badges, not tags

## Colors

One accent color at three intensities, a rust structural tone, and two neutrals on black. The palette is extracted directly from the logo's signal-orange and crosshair-rust.

### Primary
- **Signal Orange** (#FF8A3D): The primary accent. Headings, active states, confirmed actions, metric values, progress bars. Used sparingly — it is the signal, and everything else is the noise floor.
- **Mid Orange** (#C76C30): Muted secondary accent for less prominent emphasis and chart fills.
- **Dim Orange** (#8A4C23): Hover borders, tertiary accents, scrollbar thumb hover. The lowest register of the signal.

### Structural
- **Crosshair Rust** (#3C2311): Borders, dividers, panel edges, tab underlines, scrollbar thumb. Drawn from the logo's crosshair reticle. Provides structure without competing with the signal.

### Neutral
- **Parchment** (#F2E6DA): Warm off-white body text. Not pure white — the warmth connects to the orange family.
- **Dust** (#A08670): Labels, captions, secondary text. Recedes but stays legible.

### Ground
- **Black** (#050605): Page background. Near-black with a faint green cast (sampled from the logo).
- **Panel** (#0E0B07): Elevated surfaces — sidebar, cards, inputs, expanders, metrics. A single step above black; the only "shadow" this system uses.

### Status
- **Warning Amber** (#E0A030): Warning states, low-confidence badges.
- **Error Red** (#E5484D): Error states, flagged items.

### Chart Ramp
Ordered brightest to darkest for genre breakdowns and data visualization: Signal Orange → #FFB27F → Mid Orange → #E9A06B → Dim Orange → #6B3B1B → #D9C3AE.

**The One Signal Rule.** Orange is the only chromatic accent in the core UI. Status colors (amber, red) appear only in their designated semantic roles — warnings and errors. No blue, no green, no purple enters the palette except through Streamlit's built-in alert components, which are overridden to use panel backgrounds with colored left borders.

## Typography

**Display Font:** Michroma — a wide geometric sans-serif with an industrial character. Used for all headings, the DISCO wordmark, and metric values. Always uppercase, always tracked out (0.18em). Never used for body text.

**Body Font:** Chakra Petch — a techy Thai-Latin sans with squared terminals that reads like data-terminal output. Used for all body text, labels, buttons, and UI copy. The workhorse face.

### Hierarchy
- **Display** (Michroma 400, 2.1rem, uppercase, 0.18em tracking): Page title / wordmark only.
- **Headline** (Michroma 400, 1.35rem, uppercase, 0.18em tracking): Section headings (h2). Orange.
- **Title** (Michroma 400, 1.05rem, uppercase, 0.18em tracking): Subsection headings (h3). Orange.
- **Subhead** (inherited, uppercase, 0.12em tracking): h4–h6. Orange.
- **Body** (Chakra Petch 400): All running text, track info, reasoning blocks. Parchment color.
- **Label** (Chakra Petch 600, uppercase, 0.14em tracking): Buttons, tab labels, metric labels. Orange or Dust depending on role.
- **Caption** (Chakra Petch 400, 0.04em tracking): Timestamps, playlist IDs, secondary metadata. Dust color.

**The Terminal Rule.** All headings and interactive labels are uppercase with letter-spacing. This is non-negotiable — it is the system's primary typographic identity, connecting every label to the military/intelligence register of the logo.

## Layout

Streamlit's wide layout with an expanded sidebar. No custom grid — the framework's column system handles all arrangements.

- **Sidebar:** Panel background, rust right border. Dashboard stats (metrics), user selector, ID chain documentation.
- **Main area:** Three-tab structure (Add Track, Library, Flagged). Each tab owns its vertical scroll.
- **Track cards:** Full-width within their column, with status-colored 2px borders.
- **Spacing rhythm:** 1rem padding inside panels and cards, 0.5rem vertical margin between cards.
- **Columns:** Typically 3:1 (content:status) within track cards; 3-column filter bars in Library.

## Elevation & Depth

Flat. No box shadows anywhere in the system. Depth is communicated entirely through tonal layering:

- **Ground layer:** Black (#050605) — the page itself.
- **Surface layer:** Panel (#0E0B07) — sidebar, cards, inputs, expanders, metrics, JSON viewers. One step up from ground.
- **Border articulation:** Rust (#3C2311) 1px borders define panel edges. Status-colored 2px borders on track cards encode state (orange=added, amber=Spotify found but not routed, red=flagged, gray=default).
- **Accent edge:** 3px orange left border on metrics — the only asymmetric border in the system.

**The Flat Ground Rule.** Never introduce `box-shadow`, `drop-shadow`, or `filter: shadow` to this system. If a new element needs visual separation, give it a Panel background and a Rust border. The logo itself is flat; the interface follows.

## Shapes

Zero border-radius is the system's defining shape language. Every element — buttons, inputs, cards, expanders, alerts, JSON blocks, scrollbars — is squared off. This is enforced globally through CSS overrides on Streamlit's default rounded components.

The sole exception is genre confidence badges (0.3rem border-radius), which use a pill-like shape to distinguish them as inline classification markers rather than structural UI elements.

**The Square Edge Rule.** New components get `border-radius: 0`. Do not introduce rounded corners, pills, or circles except for intentional data-badge exceptions following the confidence badge pattern.

## Components

### Buttons
**Character:** Selector switches — outlined, squared, uppercase, tracked.

- **Outlined (default):** Transparent background, 1px orange border, orange text. On hover: fills solid orange, text goes black. The standard interactive element.
- **Primary:** Solid orange background, black text. On hover: lightens to #FFA366. Used for the main CTA ("Process Reel").
- **All buttons:** `border-radius: 0`, `text-transform: uppercase`, `letter-spacing: 0.14em`, `font-weight: 600` (Chakra Petch). No border-radius, no shadows.

### Inputs
**Character:** Data-entry fields in a terminal.

- Panel background, 1px rust border, zero border-radius.
- On focus: border shifts to orange. Caret color: orange.
- Text: Parchment. Placeholder: inherits muted styling.

### Metrics (Sidebar)
**Character:** Instrument readouts.

- Panel background, 1px rust border, 3px solid orange left accent.
- Label: uppercase, 0.14em tracking, Dust color, 0.75rem.
- Value: Michroma face, orange color. The logo's font family displaying the number.

### Track Cards
**Character:** Intelligence reports — bordered dossiers with status encoding.

- Panel background (overridden from inline styles by theme).
- 2px border whose color encodes status:
  - **Signal Orange:** Successfully added to Spotify playlist.
  - **Amber (#ffaa00):** Found on Spotify but not yet routed.
  - **Red (#ff4444):** Flagged for manual review.
  - **Gray (#888888):** Default / pending state.
- Internal layout: 3:1 columns (content | status indicators).
- Actions row: three-column grid of action buttons (Delete, Resolve, Wrong ID).
- Genre confidence badge: inline pill with tinted background (`{color}20` opacity) and colored text.

### Tabs
**Character:** Mission mode selector.

- Rust bottom border on the tab bar.
- Orange highlight bar on the active tab.
- Tab labels: uppercase, 0.14em tracking.

### Expanders
**Character:** Classified details — collapsed by default, revealed on demand.

- Panel background, 1px rust border, zero border-radius.
- Summary text: orange on hover.

### Login Screen
**Character:** Access gate.

- Centered logo (falls back to text wordmark + triple-stripe divider).
- Password input with the standard input styling.
- "Enter" button in primary (solid orange) style.

### Triple-Stripe Divider
**Character:** The logo's signature — three horizontal bars at decreasing opacity.

- Three 3px-height spans, orange, at 100% / 70% / 40% opacity.
- Used as a brand divider, particularly on the login screen fallback.

## Do's and Don'ts

### Do:
- **Do** use Signal Orange (#FF8A3D) as the sole chromatic accent outside of semantic status colors.
- **Do** keep all headings and labels uppercase with letter-spacing — Michroma at 0.18em for headings, Chakra Petch at 0.14em for labels.
- **Do** use tonal layering (Black → Panel) instead of shadows for depth.
- **Do** use 1px Rust borders for structural separation and status-colored 2px borders on track cards.
- **Do** keep `border-radius: 0` on all structural elements.
- **Do** use the chart ramp (brightest → darkest) for data visualization, starting with Signal Orange.

### Don't:
- **Don't** introduce `box-shadow` or `drop-shadow` anywhere. The system is flat.
- **Don't** add rounded corners, pill shapes, or circular elements to structural UI (badges are the exception).
- **Don't** use blue, green, purple, or any non-orange chromatic color for accents. Status amber and red are semantic-only.
- **Don't** mix font families — Michroma is for headings and metric values, Chakra Petch is for everything else. Never use Michroma for body text.
- **Don't** use lowercase or untracked text for headings, tabs, button labels, or metric labels.
- **Don't** use Streamlit's default styling — override rounded corners, colored backgrounds, and default fonts to match the system.

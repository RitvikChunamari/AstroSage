---
name: AstroSage Planetarium
description: A personal planetarium on a Swiss editorial grid
colors:
  paper: '#101417'
  ink: '#f0eee7'
  muted: '#a1aaae'
  line: '#343d42'
  accent: '#e5b77b'
  accent-hover: '#f3cea0'
  surface: '#1c2429'
  field: '#171e23'
  positive: '#9abaae'
  day-paper: '#eeece5'
  day-ink: '#20272a'
  day-muted: '#5d666b'
  day-accent: '#8c4d19'
typography:
  display:
    fontFamily: 'Archivo, Helvetica Neue, sans-serif'
    fontSize: 'clamp(42px, 4.3vw, 66px)'
    fontWeight: 450
    lineHeight: 1.02
    letterSpacing: '-0.04em'
  title:
    fontFamily: 'Archivo, Helvetica Neue, sans-serif'
    fontSize: '42px'
    fontWeight: 450
    letterSpacing: '-0.035em'
  body:
    fontFamily: 'Archivo, Helvetica Neue, sans-serif'
    fontSize: '15px'
    lineHeight: 1.75
  label:
    fontFamily: 'Archivo, Helvetica Neue, sans-serif'
    fontSize: '12px'
    fontWeight: 600
    letterSpacing: '0.07em'
rounded:
  flat: '0px'
spacing:
  small: '8px'
  medium: '16px'
  large: '24px'
  gutter: '44px'
components:
  send-button:
    backgroundColor: '{colors.accent}'
    textColor: '{colors.paper}'
    rounded: '{rounded.flat}'
    width: '44px'
    height: '44px'
  send-button-hover:
    backgroundColor: '{colors.accent-hover}'
  question-input:
    backgroundColor: '{colors.field}'
    textColor: '{colors.ink}'
    rounded: '{rounded.flat}'
    padding: '10px 8px'
---
# Design System: AstroSage

## Overview
An astronomy and planetarium environment on a precise Swiss grid. The dim-room use scene determines the dark default: charcoal, warm white, and amber borrowed from the opening nebula image. Imagery and conversation retain equal columns. The interface supports exploration through text, speech, and image expansion; it is a working application rather than a promotional page.

## Colors
Night defaults: charcoal #101417, ink #f0eee7, secondary text #a1aaae, rules #343d42, amber action #e5b77b. Day view uses paper #eeece5, ink #20272a, secondary #5d666b and dark amber #8c4d19. Persisted theme key: astrosage-planetarium-theme. Green is reserved for actual connection status. No invented measurements or animated telemetry.

## Typography
Self-hosted Archivo under SIL OFL. Desktop brand 34px/600; welcome 42–66px/450 with -0.04em tracking; image title 42px/450; conversation 15px with 1.75 line height; questions 21px; captions 13px. Section names are functional panel labels, 11px uppercase with .11em tracking. Metadata uses tabular numerals where relevant.

## Layout
Maximum width 1720px, desktop margins 48px, equal grid columns separated by a 44px gap and a thin rule. The observatory image and conversation share vertical alignment. Metadata and composer anchor the bottom of each column. At 1099px margins and gutters tighten. At 720px columns stack, margins become 20px, and the decorative orbit is removed. Conversation scroll follows new content only when the reader is near the end.

## Elevation & Depth
Flat, square controls and hairline divisions. Real astronomical photography provides depth. A dark bottom scrim makes the image title and agency legible over photographs. The native image dialog uses a dark backdrop and Escape/focus restoration.

## Shapes
Circular orbit brand mark; squared image frame and action buttons. Two fine corner marks frame the observation without implying coordinates or measured data. Decorative orbit in the desktop welcome is subdued and does not interfere with content.

## Components
Observation: full image, visible source credit, overlaid title, expand control, caption, real supplied distance, source link and explore action. Conversation: empty-state suggestions, readable message hierarchy, thinking/listening states, streaming transcript. Composer: visible label, text field, send, microphone and stop controls. Clear has undo. Focus rings use the accent. Day/night control is persistent. Reduced motion disables transitions and dialog entrance.

## Do's and Don'ts
Preserve factual image metadata and source links. Keep astronomy imagery and conversation equally prominent. Preserve professional speech settings and existing app behavior. Use only free local assets and tools. Avoid decorative dashboards, fake telescope telemetry, glass panels, or themed copy that obscures actions.

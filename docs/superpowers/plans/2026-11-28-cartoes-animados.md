# Cartões Animados de Máquinas Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign the per‑miner card (minerCard) in `minerador/static/index.html` to be minimalistic, CSS‑only animated, lightweight for 8 GB RAM Mac, respecting `html.leve`, `prefers-reduced-motion`, and off‑screen pausing.

**Architecture:** We will replace the current `minerCard` function with a slimmer version that builds the card markup from a small set of reusable CSS classes. The animation will use `transform` and `opacity` driven by a `--t` CSS variable that preserves state across re‑renders. The card will stop animating when out of view (`paused` class) and will respect the `html.leve` mode by disabling all external glows.

**Tech Stack:** Pure HTML, CSS (custom properties), vanilla JavaScript; no external libraries, no build step.

**Spec:** `minerador/static/index.html` (lines 1023‑1068 for `minerCard`, lines 226‑251 for `.mcard` CSS, line ~1335 for `render`, line 2248 for polling).

...

## Global Constraints

[...]

## Review Focus

[...]

## Tasks

### Task 1: Write a failing test for minerCard

- [ ] **Step 1: Write the failing test**

Use pytest and the existing test structure. Assert that the rendered minerCard HTML contains the expected elements: title, hashrate sparkline, status label.

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/... -v`
Expected: FAIL with "function not defined".

- [ ] **Step 3: Commit**

### Task 2: Implement the new minerCard function

- [ ] **Step 1: Implement the new `minerCard` function**

Build the card markup using only semantic HTML and CSS classes, with no inline styles; the function returns a string of HTML.

- [ ] **Step 2: Run test to verify it passes**

Run: `pytest tests/... -v`
Expected: PASS

- [ ] **Step 3: Commit**

### Task 3: Add CSS animation classes

- [ ] **Step 1: Add/extend the CSS** in `index.html` to define `.mcard`, `.sparkSvg`, `.dayStrip`, and animation classes that use `transform` and `opacity` driven by a `--t` variable; ensure no `backdrop-filter` is used.

- [ ] **Step 2: Run the full test suite**

### Task 4: Modify `render()`

- [ ] **Step 1: Modify the `render()` function** (around line 1335) to call the new `minerCard` and ensure the generated HTML includes the `--t` variable for animation continuity.

### Task 5: Add paused logic

- [ ] **Step 1: Add JavaScript** to update the `--t` variable on each poll (`setInterval`) and to toggle the `paused` class when the card is out of view (using IntersectionObserver).

### Task 6: Verify paused behaviour

### Task 7: Run the full test suite (`pytest`)

### Task 8: Commit the changes with a concise Portuguese commit message following the attribution line.
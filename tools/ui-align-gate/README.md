# ui-align-gate

Deterministic UI checks for this app. Capture each screen state as `<screen>__<state>.png` and `.xml` (a screenshot and
`uiautomator dump`) into one folder, then run:

```bash
tools/ui-align-gate/ui-align-gate captures/before
```

A capture is clean when `gates.json` reports 0 hard failures: edges and padding within 1 px, equal gaps between stacked
rows, controls centred in their rows, nothing outside the window or under the system bars, touch targets of at least 44 dp,
text contrast of at least 4.5:1, and every interactive node carrying `<app>.<screen>.<role>[.<id>]` as its resource id.
The kit in `ui/components` tags its controls with `uiTag(screen, role, id)` and `App` publishes the tags with
`testTagsAsResourceId`. `gates-motion.json` lists animations over 300 ms, scales from zero, and movement without a
reduced-motion path.

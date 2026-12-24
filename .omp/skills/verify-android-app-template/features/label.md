# Launcher label

A custom label can differ from the Gradle project name.

## Sub-features

- `label`: Launcher label.

## How to get to it (user POV)

Pass `--app-name "Orchard Tools"` during creation.

## Driving it with the project generator

Preconditions: Complete Launch in `skill://verify-android-app-template`.

- **Check the result.** Check `androidApp/src/main/res/values/strings.xml` for the space in `Orchard Tools`.

## Gotchas

Run `python3 -B -m unittest test_create_app.py` for the `Fish & Chips` case. The XML must contain `&amp;` and decode to a single ampersand.

# Project generation

The generator creates a separate project with a chosen application ID.

## Sub-features

- `project`: Project generation.

## How to get to it (user POV)

Run `python3 -B create-app.py OrchardTools org.example.orchard "$app" --app-name "Orchard Tools"` in Launch.

## Driving it with the project generator

Preconditions: Complete Launch in `skill://verify-android-app-template`.

- **Check the result.** Compare the Gradle application ID and the activity package in `androidApp/src/main/kotlin/org/example/orchard/MainActivity.kt`.

## Gotchas

This verifies generation. It does not compile the project or launch an emulator.

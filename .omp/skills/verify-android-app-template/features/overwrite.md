# Destination protection

An existing project blocks a second creation.

## Sub-features

- `overwrite`: Destination protection.

## How to get to it (user POV)

Try `python3 -B create-app.py OtherApp org.example.other "$app"` after the first command.

## Driving it with the project generator

Preconditions: Complete Launch in `skill://verify-android-app-template`.

- **Check the result.** Require a nonzero exit and `Destination already exists:`. Recheck the original application ID.

## Gotchas

Use only the directory created by the batch, never an existing project.

# Theme on Android

The app follows the system's light and dark mode. From Android 12 on it takes its colours from the wallpaper.

## Sub-features

- `theme`: Theme on Android.

## How to get to it (user POV)

Open the generated app and switch the phone between light and dark mode.

## Driving it with the emulator

Preconditions: Complete Launch in `skill://verify-android-app-template`, but keep the generated project. Build it with `./gradlew :androidApp:assembleDebug`. Boot one emulator with Android 11 and one with Android 12 or later, each on a KVM server.

On each emulator, run this block for `no` and for `yes`:

```bash
adb -s "$serial" install -r androidApp/build/outputs/apk/debug/androidApp-debug.apk
adb -s "$serial" shell cmd uimode night "$night"
adb -s "$serial" shell am force-stop org.example.orchard
adb -s "$serial" shell am start -W -n org.example.orchard/.MainActivity
adb -s "$serial" exec-out screencap -p > "$serial-night-$night.png"
```

- **Check the result.** Every picture shows `Orchard Tools` at the top and `Nothing here yet` in the middle, on a light background for `no` and a dark one for `yes`. For a change that must keep the look, take the same pictures from the base commit and compare them pixel by pixel.

## Gotchas

`DynamicColors.android.kt` returns no wallpaper colours before Android 12, so only the Android 11 emulator reaches the fixed colours.

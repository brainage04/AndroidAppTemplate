# AndroidAppTemplate

`create-app.py` creates a Compose Multiplatform 1.13.0 app for Android, Linux, iOS, macOS and Windows.

## Create an app

```sh
python3 -B create-app.py MyApp io.github.brainage04.myapp
```

`--app-name "My App"` sets the name shown in the launcher and in the app when it differs from `MyApp`. The command refuses a destination that exists or lies inside the template.

Each app gets a signing key of its own in `.signing/`, which git ignores. Android only installs an update that is signed with the same key, so keep a copy of that folder in a safe place.

## Modules

- `shared` holds the screens, the theme and the texts. New screens go here and use the parts in `ui/components`.
- `androidApp` holds the activity, the manifest and the icon.
- `desktopApp` opens the same screens in a window on Linux, macOS and Windows.
- `iosApp` is the Xcode project that opens the same screens on an iPhone or iPad.
- `baselineprofile` records the Android baseline profile.
- `tools/ui-align-gate` checks screenshots for alignment, contrast and touch targets.

## Build and run

Compose Multiplatform 1.13.0 needs the Android SDK platform 37.1.

| System | Build on | Command |
|---|---|---|
| Android | any | `./gradlew :androidApp:assembleDebug` |
| Linux | Linux | `./gradlew :desktopApp:createDistributable` |
| Windows | Windows | `./gradlew :desktopApp:packageMsi` |
| macOS | Mac with an Apple chip | `./gradlew :desktopApp:packageDmg` |
| iOS | Mac with Xcode | open `iosApp/iosApp.xcodeproj` and run it |

`./gradlew :desktopApp:run` starts the desktop app without packaging it.

`.github/workflows/build.yml` builds and starts the app on all five systems and keeps a picture of each. It only runs in public repos, where GitHub's machines are free.

Nothing is signed by Apple or Microsoft. macOS and Windows warn before the first start, and iOS runs in the simulator only.

## Icon

A new app starts with a placeholder icon, and `./gradlew check` fails until it is replaced. Draw a foreground, a background and a one-colour version for themed icons, and name them in `androidApp/src/main/res/mipmap-anydpi/ic_launcher.xml`. Keep the shapes inside the middle 66 of the 108 units, because phones cut the rest to their own shape.

The desktop app takes `desktopApp/src/main/resources/icon.png`, 256 x 256 pixels, for its window and its installers.

`python3 check-launcher-icon.py PATH` checks any app.

## Text fields

Android rebuilds the screen on a rotation, and closes the app in the background when it needs memory. A text field with `state = rememberTextFieldState()` keeps its text through both. The dialog or page around it is kept by `rememberSaveable`. Compose finds both again by their place in the tree, so a layout for a wide screen must not put them in another branch.

`check-typed-text.py` runs before every Android build and fails when a field or its dialog would be lost. What must not be saved needs its reason on the line. A password, for example, belongs in an `OutlinedSecureTextField`:

```kotlin
val password = remember { TextFieldState() } // typed text: a password is never saved
```

`python3 check-typed-text.py PATH` checks any app.

## Test state restoration

Run `./gradlew :androidApp:testDebugUnitTest --tests '*.TypedTextTest'`. The test starts `MainActivity` again with a parcelled state bundle. It checks the draft and saved item in landscape and a cancelled draft in Arabic night mode. It does not kill the process.

When you replace the sample screen, adapt the checks to your app:

- Create and edit an item. Rotate the device, change the font scale, switch themes and try a right-to-left locale. Check the draft before saving and the item after saving.
- Background the app, kill its process and reopen it from Recents. Check that the draft returns and that cancelled edits stay discarded.
- Change the time zone across a daylight saving gap and overlap. Reboot and check that each alarm fires once at the expected time.
- Deny notification permission, grant it and then revoke it. Check delivery and the controls that depend on permission.
- Export a large collection and import it into an empty app. Compare the records. Repeat with low storage and check that a failed import leaves existing data intact.
- Go offline during a save. Reconnect on a slow network and check that retrying creates no duplicates.

## Checks on GitHub

The Android job runs Detekt with `.github/detekt.yml` and Semgrep Community with `.github/semgrep.yml`. Detekt allows capitalised Compose functions and leaves file names and line length to the project. Semgrep rejects `Thread.sleep` in Kotlin tests.

Keep Kotlin at the newest stable version, also where CodeQL cannot read it yet. In a public app repo, leave `java-kotlin` out of the CodeQL languages until [issue 1](https://github.com/brainage04/AndroidAppTemplate/issues/1) is closed, and keep the other languages on. Android lint runs in `./gradlew check` and covers the app until then.

## Check for dependency updates

Run `./gradlew -I gradle/versions.init.gradle --no-configuration-cache --no-parallel dependencyUpdates`. Review `build/dependencyUpdates/report.txt` for newer versions, including previews. The init script loads the versions plugin only for this command.

## Test the generator

```sh
python3 -B -m unittest test_create_app.py test_check_typed_text.py
```

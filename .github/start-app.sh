#!/usr/bin/env bash
# usage: start-app.sh android|linux|macos|windows|ios
set -euo pipefail
system=$1
wait_seconds=20
mkdir -p pictures
picture=pictures/$system.png
apps=desktopApp/build/compose/binaries/main/app

trap 'kill $(jobs -p) 2>/dev/null || true' EXIT

start_desktop() {
  "$1" > "pictures/$system.log" 2>&1 &
  app=$!
  sleep "$wait_seconds"
}

stop_desktop() {
  kill -0 "$app" || { cat "pictures/$system.log"; echo "The app did not stay open"; exit 1; }
}

case $system in
  android)
    apk=$(ls androidApp/build/outputs/apk/debug/*.apk)
    package=$(sed -n 's/.*applicationId = "\(.*\)".*/\1/p' androidApp/build.gradle.kts)
    adb install "$apk"
    adb shell am start -W -n "$package/.MainActivity"
    sleep "$wait_seconds"
    adb exec-out screencap -p > "$picture"
    adb shell pidof "$package"
    ;;
  linux)
    sudo apt-get update -q
    sudo apt-get install -q -y xvfb imagemagick
    Xvfb :99 -screen 0 1000x760x24 &
    export DISPLAY=:99
    start_desktop "$(ls "$apps"/*/bin/*)"
    import -window root "$picture"
    stop_desktop
    ;;
  macos)
    start_desktop "$(ls "$apps"/*.app/Contents/MacOS/*)"
    screencapture -x "$picture"
    stop_desktop
    ;;
  windows)
    start_desktop "$(ls "$apps"/*/*.exe)"
    powershell -NoProfile -Command "
      Add-Type -AssemblyName System.Windows.Forms, System.Drawing
      \$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
      \$image = New-Object System.Drawing.Bitmap \$screen.Width, \$screen.Height
      [System.Drawing.Graphics]::FromImage(\$image).CopyFromScreen(\$screen.Location, [System.Drawing.Point]::Empty, \$screen.Size)
      \$image.Save((Join-Path (Get-Location) '$picture'))"
    stop_desktop
    ;;
  ios)
    bundle=$(sed -n 's/^PRODUCT_BUNDLE_IDENTIFIER = //p' iosApp/Config.xcconfig)
    device=$(xcrun simctl list devices available | sed -n 's/^ *iPhone.*(\([0-9A-F-]\{36\}\)).*/\1/p' | head -1)
    xcrun simctl boot "$device"
    xcrun simctl bootstatus "$device"
    xcrun simctl install "$device" build/ios/Build/Products/Debug-iphonesimulator/*.app
    xcrun simctl launch "$device" "$bundle"
    sleep "$wait_seconds"
    xcrun simctl io "$device" screenshot "$picture"
    xcrun simctl spawn "$device" launchctl list | grep -F "$bundle" | grep -E '^[0-9]+'
    ;;
  *)
    echo "unknown system $system" >&2
    exit 2
    ;;
esac

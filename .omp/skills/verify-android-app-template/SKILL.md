---
name: verify-android-app-template
description: Verify AndroidAppTemplate with the project generator after changes to project generation, launcher label, destination protection.
---

# Verify AndroidAppTemplate

## Doctor

Run `test -f create-app.py && test -d baselineprofile/src/main/kotlin && command -v python3 keytool` in the checkout root first and after any surprise. Stop on failure.

## Launch

Use a fresh checkout. Run this batch once in Bash. Do not share the checkout between concurrent runs.

```bash
set -euo pipefail
out=$(mktemp -d -t android-template-run.XXXXXX)
echo "$out"
(
set -x
test -f create-app.py && test -d baselineprofile/src/main/kotlin && command -v python3 && command -v keytool
tmp=$(mktemp -d -t android-template.XXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
app="$tmp/OrchardTools"
python3 -B create-app.py OrchardTools org.example.orchard "$app" --app-name 'Orchard Tools'
grep -F 'applicationId = "org.example.orchard"' "$app/androidApp/build.gradle.kts"
grep -F 'package org.example.orchard' "$app/androidApp/src/main/kotlin/org/example/orchard/MainActivity.kt"
python3 -c 'import sys, xml.etree.ElementTree as ET; assert ET.parse(sys.argv[1]).findtext("string[@name=\"app_name\"]") == "Orchard Tools"' "$app/androidApp/src/main/res/values/strings.xml"
if python3 -B create-app.py OtherApp org.example.other "$app" >"$tmp/retry" 2>&1; then
  echo 'Generator accepted a populated destination' >&2
  exit 1
fi
grep -F "Destination already exists: $app" "$tmp/retry"
grep -F 'applicationId = "org.example.orchard"' "$app/androidApp/build.gradle.kts"
) 2>&1 | tee "$out/run.log"
test -s "$out/run.log"
```

## Drive

Read `skill://verify-android-app-template/features/README.md`. Launch drives these paths together. Check each entry before reporting it.

## Evidence

Require exit zero and the expected app ID before and after a rejected second creation, the package line and the launcher label. Keep `run.log` and the outputs in the printed directory. A missing marker blocks that feature.

## Cleanup

The trap removes the generated project and retry output. Keep the command trace. Confirm `test -s "$out/run.log"` afterwards.

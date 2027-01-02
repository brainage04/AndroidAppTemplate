import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent
TEMPLATE_PACKAGE = "io.github.brainage04.androidapptemplate"


class CreateAppTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.app = Path(directory.name) / "Menu"

    def create(self, package_name, *options):
        subprocess.run(
            [sys.executable, str(TEMPLATE / "create-app.py"), "Menu", package_name, str(self.app), *options],
            check=True,
        )

    def test_label_preserves_ampersand(self):
        self.create("org.example.menu", "--app-name", "Fish & Chips")
        self.assertIn("<string>Fish &amp; Chips</string>", (self.app / "iosApp/iosApp/Info.plist").read_text(encoding="utf-8"))
        for resources in ("androidApp/src/main/res", "shared/src/commonMain/composeResources"):
            with self.subTest(resources=resources):
                strings = self.app / resources / "values/strings.xml"
                self.assertIn("Fish &amp; Chips", strings.read_text(encoding="utf-8"))
                self.assertEqual(ET.parse(strings).findtext("string[@name='app_name']"), "Fish & Chips")

    def test_every_source_file_moves_to_the_new_package(self):
        for package_name in ("org.example.menu", "io.github.brainage04.menu"):
            with self.subTest(package_name=package_name):
                self.app = self.app.with_name(package_name)
                self.create(package_name)
                template_sources = [path for path in TEMPLATE.glob("*/src/**/*.kt") if "build" not in path.parts]
                sources = list(self.app.glob("*/src/**/*.kt"))
                self.assertEqual(len(sources), len(template_sources))
                self.assertEqual({path.relative_to(self.app).parts[0] for path in sources},
                                 {"androidApp", "baselineprofile", "desktopApp", "shared"})
                for path in sources:
                    package = path.read_text(encoding="utf-8").partition("package ")[2].partition("\n")[0]
                    self.assertTrue(package.startswith(package_name), path)
                    self.assertEqual(path.parent.parts[-len(package.split(".")):], tuple(package.split(".")))

    def test_ios_identifier_has_no_underscore(self):
        self.create("org.example.my_menu")
        config = (self.app / "iosApp/Config.xcconfig").read_text(encoding="utf-8").splitlines()
        self.assertIn("PRODUCT_BUNDLE_IDENTIFIER = org.example.my-menu", config)
        self.assertIn("PRODUCT_NAME = Menu", config)

    def test_label_escapes_characters_that_would_break_android_or_show_escapes(self):
        app_name = r"""@Mom's 50% "Best" <&> C:\new"""
        self.create("org.example.menu", "--app-name", app_name)
        android_strings = self.app / "androidApp/src/main/res/values/strings.xml"
        label = ET.parse(android_strings).getroot().find("string[@name='app_name']")
        self.assertEqual(label.text, r"""\@Mom\'s 50% \"Best\" <&> C:\\new""")
        self.assertEqual(label.get("formatted"), "false")
        compose_strings = self.app / "shared/src/commonMain/composeResources/values/strings.xml"
        self.assertEqual(ET.parse(compose_strings).findtext("string[@name='app_name']"), r"""@Mom's 50% "Best" <&> C:\\new""")
        plist = ET.parse(self.app / "iosApp/iosApp/Info.plist").getroot()
        self.assertEqual(plist.findtext("dict/string"), app_name)

    def test_refuses_blank_or_control_character_app_names(self):
        for app_name in ("", "   ", "Bad\nName"):
            with self.subTest(app_name=app_name):
                result = subprocess.run(
                    [sys.executable, str(TEMPLATE / "create-app.py"), "Menu", "org.example.menu", str(self.app),
                     "--app-name", app_name],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("--app-name", result.stderr)
                self.assertFalse(self.app.exists())

    def test_refuses_package_segments_that_are_kotlin_keywords(self):
        for package_name in ("org.example.class", "org.example.object.ui", "io.github.brainage04.when"):
            with self.subTest(package_name=package_name):
                result = subprocess.run(
                    [sys.executable, str(TEMPLATE / "create-app.py"), "Menu", package_name, str(self.app)],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("Kotlin keyword", result.stderr)
                self.assertFalse(self.app.exists())

    def test_packages_equal_to_or_around_the_template_package_move(self):
        template_sources = [path for path in TEMPLATE.glob("*/src/**/*.kt") if "build" not in path.parts]
        for package_name in (TEMPLATE_PACKAGE, "io.github.brainage04", TEMPLATE_PACKAGE + ".nested"):
            with self.subTest(package_name=package_name):
                self.app = self.app.with_name(package_name)
                self.create(package_name)
                sources = list(self.app.glob("*/src/**/*.kt"))
                self.assertEqual(len(sources), len(template_sources))
                for path in sources:
                    package = path.read_text(encoding="utf-8").partition("package ")[2].partition("\n")[0]
                    self.assertTrue(package.startswith(package_name), path)
                    self.assertEqual(path.parent.parts[-len(package.split(".")):], tuple(package.split(".")))
                if package_name == "io.github.brainage04":
                    old_tree = self.app / "shared/src/commonMain/kotlin/io/github/brainage04/androidapptemplate"
                    self.assertFalse(old_tree.exists())

    def test_refuses_a_destination_inside_the_template(self):
        template = self.app.parent / "template"
        template.mkdir()
        shutil.copy2(TEMPLATE / "create-app.py", template / "create-app.py")
        destination = template / "out" / "Menu"
        result = subprocess.run(
            [sys.executable, str(template / "create-app.py"), "Menu", "org.example.menu", str(destination)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("inside the template", result.stderr)
        self.assertFalse(destination.exists())

    def test_ignored_local_artifacts_and_empty_directories_are_not_copied(self):
        template = self.app.parent / "template"
        shutil.copytree(
            TEMPLATE, template,
            ignore=shutil.ignore_patterns(".git", ".gradle", ".kotlin", "build", ".signing", "captures", "pictures"),
        )
        for name in (".idea/workspace.xml", ".venv/pyvenv.cfg", "captures/shot.png", "pictures/linux.png",
                     "app/build/out.txt", "iosApp/iosApp.xcodeproj/xcuserdata/me.plist", ".DS_Store"):
            path = template / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("junk", encoding="utf-8")
        subprocess.run(
            [sys.executable, str(template / "create-app.py"), "Menu", "org.example.menu", str(self.app)],
            check=True, capture_output=True, text=True,
        )
        for name in (".idea", ".venv", "captures", "pictures", "app", "mutants", ".omp",
                     "iosApp/iosApp.xcodeproj/xcuserdata", ".DS_Store"):
            self.assertFalse((self.app / name).exists(), name)
        self.assertEqual(
            [str(path.relative_to(self.app)) for path in self.app.rglob("*") if path.is_dir() and not any(path.iterdir())],
            [],
        )

    def test_generated_app_keeps_no_template_names_or_readme(self):
        self.create("org.example.menu")
        for path in self.app.rglob("*"):
            self.assertNotIn("androidapptemplate", path.name.lower())
            if path.is_file() and path.suffix not in {".jar", ".jks", ".png"}:
                self.assertNotIn("androidapptemplate", path.read_text(encoding="utf-8").lower(), path)
        for name in ("README.md", "create-app.py", "test_create_app.py"):
            self.assertFalse((self.app / name).exists(), name)
        self.assertTrue((self.app / "tools/ui-align-gate/README.md").is_file())

    def check_icon(self):
        return subprocess.run(
            [sys.executable, str(self.app / "check-launcher-icon.py")], capture_output=True, text=True,
        )

    def test_icon_check_wants_an_own_adaptive_icon_with_a_themed_layer(self):
        self.create("org.example.menu")
        resources = self.app / "androidApp/src/main/res"
        manifest = self.app / "androidApp/src/main/AndroidManifest.xml"
        icon = resources / "mipmap-anydpi/ic_launcher.xml"

        def use(pattern, replacement):
            icon.write_text(icon.read_text(encoding="utf-8").replace(pattern, replacement), encoding="utf-8")

        self.assertIn("placeholder", self.check_icon().stderr)
        desktop = self.app / "desktopApp/src/main/resources/icon.png"
        use("ic_launcher_placeholder", "ic_menu")
        placeholder = resources / "drawable/ic_launcher_placeholder.xml"
        drawing = placeholder.rename(placeholder.with_name("ic_menu.xml"))
        self.assertIn("resources/icon.png: still the template's placeholder", self.check_icon().stderr)
        picture = desktop.read_bytes()
        desktop.unlink()
        self.assertIn("resources/icon.png: missing", self.check_icon().stderr)
        for wrong in (b"", b"<svg/>", picture[:16] + (512).to_bytes(4) * 2 + picture[24:]):
            with self.subTest(wrong=wrong[:24]):
                desktop.write_bytes(wrong)
                self.assertIn("not a PNG of 256 x 256", self.check_icon().stderr)
        desktop.write_bytes(picture + b"own")
        self.assertEqual(self.check_icon().returncode, 0)
        round_shape = drawing.read_text(encoding="utf-8")
        for path in ("M54,17a37,37 0,1 1,0 74", "M17,54H91", "M54,54Q100,54 100,100",
                     "M54,54a5,5 0 100,10 5,5 0 1040,0"):
            with self.subTest(path=path):
                drawing.write_text(re.sub('pathData="[^"]*"', f'pathData="{path}"', round_shape), encoding="utf-8")
                self.assertIn("a round icon shows 36", self.check_icon().stderr)
        small = round_shape.replace('viewportWidth="108"', 'viewportWidth="54"').replace('viewportHeight="108"', 'viewportHeight="54"')
        drawing.write_text(small, encoding="utf-8")
        self.assertIn("a round icon shows 36", self.check_icon().stderr)
        drawing.write_text(round_shape, encoding="utf-8")
        adaptive = icon.read_text(encoding="utf-8")
        for inset, code in (("0dp", 0), ("-20%", 1)):
            with self.subTest(inset=inset):
                use('<foreground android:drawable="@drawable/ic_menu" />',
                    f'<foreground><inset android:drawable="@drawable/ic_menu" android:inset="{inset}" /></foreground>')
                self.assertEqual(self.check_icon().returncode, code)
                icon.write_text(adaptive, encoding="utf-8")
        use('<monochrome android:drawable="@drawable/ic_menu" />', "")
        self.assertIn("no monochrome layer", self.check_icon().stderr)
        icon.unlink()
        self.assertIn("not an adaptive icon", self.check_icon().stderr)
        manifest.write_text(manifest.read_text(encoding="utf-8").replace('android:icon="@mipmap/ic_launcher"', ""),
                            encoding="utf-8")
        result = self.check_icon()
        self.assertIn("default robot", result.stderr)
        self.assertEqual(result.returncode, 1)

    def test_every_app_gets_a_signing_key_of_its_own(self):
        keys = set()
        for name in ("One, Two", "Fish & Chips"):
            self.app = self.app.with_name(name)
            self.create("org.example.menu", "--app-name", name)
            signing = self.app / ".signing"
            properties = dict(line.split("=", 1) for line in (signing / "signing.properties").read_text().splitlines())
            listing = subprocess.run(
                ["keytool", "-list", "-keystore", str(signing / properties["storeFile"]), "-alias", properties["keyAlias"],
                 "-storepass", properties["storePassword"]],
                check=True, capture_output=True, text=True,
            ).stdout
            keys.add(re.search(r"SHA-256\): (\S+)", listing)[1])
            self.assertEqual((signing / "signing.properties").stat().st_mode & 0o777, 0o600)
            self.assertIn(".signing/", (self.app / ".gitignore").read_text(encoding="utf-8").splitlines())
        self.assertEqual(len(keys), 2)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ui-align-gate reads screenshots through ffmpeg")
    def test_ui_align_gate_uses_the_generated_app_id_as_tag_prefix(self):
        self.create("org.example.menu")
        captures = self.app / "captures"
        captures.mkdir()
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=white:s=1080x2400", "-frames:v", "1",
                        str(captures / "home__populated.png")], check=True)
        node = ('<node text="{t}" resource-id="{rid}" class="android.view.View" package="org.example.menu" content-desc="" '
                'checkable="false" clickable="{c}" enabled="true" scrollable="false" bounds="{b}"{end}')
        xml = ('<?xml version="1.0"?><hierarchy>' + node.format(t="", rid="", c="false", b="[0,0][1080,2400]", end=">") +
               node.format(t="Try again", rid="{rid}", c="true", b="[340,1100][740,1244]", end="/>") + "</node></hierarchy>")
        for rid, expected_failures in (("menu.home.retry", 0), ("androidapptemplate.home.retry", 1)):
            with self.subTest(rid=rid):
                (captures / "home__populated.xml").write_text(xml.replace("{rid}", rid), encoding="utf-8")
                subprocess.run([str(self.app / "tools/ui-align-gate/ui-align-gate"), str(captures)], capture_output=True)
                gates = json.loads((captures / "gates.json").read_text(encoding="utf-8"))
                self.assertEqual(gates["totals"]["by_check"]["semantics"], expected_failures)
                motion = json.loads((captures / "gates-motion.json").read_text(encoding="utf-8"))
                self.assertGreater(motion["files_scanned"], 0)
                self.assertEqual(motion["failures"], [])

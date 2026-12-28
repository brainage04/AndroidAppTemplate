import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check-typed-text.py"
SPEC = importlib.util.spec_from_file_location("check_typed_text", SCRIPT)
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)

DIALOG = "@Composable\nfun NameDialog() {\n    AlertDialog(text = { OutlinedTextField(state = rememberTextFieldState()) })\n}\n"

LOST = {
    "value by name": ("fun A() {\n    OutlinedTextField(value = text, onValueChange = { text = it })\n}", ["a.kt:2"]),
    "value by position": ("fun A() {\n    TextField(text, { text = it })\n}", ["a.kt:2"]),
    "a state of something inside the field": ("fun A() {\n    TextField(text, { text = it }, label = { Label(state = open) })\n}", ["a.kt:2"]),
    "a password by value": ("fun A() {\n    BasicSecureTextField(value = text)\n}", ["a.kt:2"]),
    "a search bar by value": ("fun A() {\n    SearchBarDefaults.InputField(query = text, onQueryChange = {})\n}", ["a.kt:2"]),
    "a state that is only remembered": ("fun A() {\n    val name = remember { TextFieldState() }\n}", ["a.kt:2"]),
    "a state after a saved one": ("fun A() {\n    val a = rememberSaveable(saver = TextFieldState.Saver) { TextFieldState() }\n    val b = TextFieldState()\n}", ["a.kt:3"]),
    "a string that looks like a reason": ('fun A() {\n    val name = TextFieldState("typed text: none")\n}', ["a.kt:2"]),
     "a comment inside the initial text": ('fun A() {\n    val name = TextFieldState("// typed text: example")\n}', ["a.kt:2"]),
     "a comment inside a multiline string": ('val sample = """\n// typed text: example"""\nval name = TextFieldState()', ["a.kt:3"]),
    "a dialog": (DIALOG + "fun A() {\n    var open by remember { mutableStateOf(false) }\n    if (open) NameDialog()\n}", ["a.kt:6"]),
    "a dialog in a block": (DIALOG + "fun A() {\n    var open by remember { mutableStateOf(false) }\n    if (open) {\n        NameDialog()\n    }\n}", ["a.kt:6"]),
    "a dialog behind else": (DIALOG + "fun A() {\n    var open by remember { mutableStateOf(0) }\n    if (open == 0) Menu() else NameDialog()\n}", ["a.kt:6"]),
    "a dialog behind else in a when without a subject": (DIALOG + "fun A() {\n    var open by remember { mutableStateOf(false) }\n    when {\n        open -> Menu()\n        else -> NameDialog()\n    }\n}", ["a.kt:6"]),
    "a dialog of a chosen item": (DIALOG + "fun A() {\n    var open by remember { mutableStateOf(null) }\n    open?.let { NameDialog() }\n}", ["a.kt:6"]),
    "a dialog that replaces what is open at the start": (DIALOG + "fun A() {\n    var open by remember { mutableStateOf(true) }\n    if (!open) NameDialog()\n}", ["a.kt:6"]),
    "a field in a trailing lambda": (DIALOG + "fun A() {\n    var open by remember { mutableStateOf(false) }\n    if (open) Form(title) { OutlinedTextField(state = name) }\n}", ["a.kt:6"]),
    "a dialog at the end of a chain": (DIALOG + "fun A() {\n    var busy by remember { mutableStateOf(false) }\n    if (busy) {\n        Spinner()\n    } else if (isEmpty) {\n        Menu()\n    } else {\n        NameDialog()\n    }\n}", ["a.kt:6"]),
    "a dialog in the middle of a chain": (DIALOG + "fun A() {\n    var busy by remember { mutableStateOf(false) }\n    if (busy) Spinner() else if (isNew) NameDialog()\n}", ["a.kt:6"]),
    "a state below the reason of another": ("fun A() {\n    val a = TextFieldState() // typed text: a password is never saved\n    val b = TextFieldState()\n}", ["a.kt:3"]),
    "a dialog two calls away": (DIALOG + "fun B() = NameDialog()\n\nfun A() {\n    var page by remember(key) { mutableIntStateOf(0) }\n    when (page) {\n        1 -> B()\n    }\n}", ["a.kt:8"]),
    "a dialog in a state object": (DIALOG + "fun A() {\n    val open = remember { mutableStateOf(false) }\n    if (open.value) NameDialog()\n}", ["a.kt:6"]),
}

KEPT = {
    "a saved field": DIALOG,
    "a saved dialog": DIALOG + "fun A() {\n    var open by rememberSaveable { mutableStateOf(false) }\n    if (open) NameDialog()\n}",
    "a state that starts over with another folder": "fun A() {\n    val folder = rememberSaveable(root.path(), saver = TextFieldState.Saver) { TextFieldState(root.path()) }\n}",
    "a password with its reason": "fun A() {\n    val password = remember { TextFieldState() } // typed text: a password is never saved\n    OutlinedSecureTextField(state = password)\n}",
    "a reason on the line before": "class Form {\n    // typed text: saved by Form.Saver\n    val name = TextFieldState()\n}",
    "a component of the app": "@Composable\nfun OutlinedTextField(state: TextFieldState) = Unit",
    "a slider": "fun A() {\n    Slider(value = level, onValueChange = { level = it })\n}",
    "a menu without a field": DIALOG + "fun A() {\n    var open by remember { mutableStateOf(false) }\n    if (open) Menu()\n    NameDialog()\n}",
    "a dialog in a separate when branch": DIALOG + "fun A(tab: Int) {\n    var showTooltip by remember { mutableStateOf(false) }\n    when (tab) {\n        0 -> if (showTooltip) Tooltip()\n        else -> NameDialog()\n    }\n}",
    "a dialog before a loading check": DIALOG + "fun A(editing: Boolean) {\n    var loading by remember { mutableStateOf(false) }\n    when {\n        editing -> NameDialog()\n        loading -> Spinner()\n        else -> Menu()\n    }\n}",
    "a field that a spinner replaces": DIALOG + "fun A() {\n    var busy by remember { mutableStateOf(false) } // typed text: nothing is loading after a restart\n    if (busy) Spinner() else NameDialog()\n}",
    "words in a comment and a string": 'fun A() {\n    // TextField(value = text)\n    Text("TextField(value = text)")\n}',
}


class CheckTypedTextTest(unittest.TestCase):
    def test_what_would_be_lost_is_named_with_its_line(self):
        for name, (code, places) in LOST.items():
            with self.subTest(name):
                self.assertEqual([problem.split(": ")[0] for problem in CHECK.problems({"a.kt": code})], places)

    def test_what_is_kept_passes(self):
        for name, code in KEPT.items():
            with self.subTest(name):
                self.assertEqual(CHECK.problems({"a.kt": code}), [])

    def test_a_dialog_from_another_file_counts(self):
        code = "fun A() {\n    var open by remember { mutableStateOf(false) }\n    if (open) NameDialog()\n}"
        self.assertEqual(len(CHECK.problems({"a.kt": code, "b.kt": DIALOG})), 1)

    def test_a_private_function_of_another_file_does_not_count(self):
        code = "fun A() {\n    var open by remember { mutableStateOf(false) }\n    if (open) NameDialog()\n}\n"
        private = DIALOG.replace("fun NameDialog", "private fun NameDialog")
        self.assertEqual(CHECK.problems({"a.kt": code + "\n@Composable\nprivate fun NameDialog() {\n    Menu()\n}", "b.kt": private}), [])
        self.assertEqual(CHECK.problems({"a.kt": code + "\n@Composable\nprivate fun NameDialog() {\n    Menu()\n}", "b.kt": DIALOG}), [])

    def test_a_project_fails_for_its_app_and_not_for_its_tests(self):
        lost = LOST["value by name"][0]
        with tempfile.TemporaryDirectory() as directory:
            for source_set, code in (("app/src/main", DIALOG), ("app/src/test", lost), ("app/src/androidTest", lost), ("src/test", lost)):
                path = Path(directory, source_set, "A.kt")
                path.parent.mkdir(parents=True)
                path.write_text(code, encoding="utf-8")
            command = [sys.executable, str(SCRIPT), directory]
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
            Path(directory, "app/src/main/A.kt").write_text(lost, encoding="utf-8")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stderr.count(":2: OutlinedTextField has no `state =`"), 1)


if __name__ == "__main__":
    unittest.main()

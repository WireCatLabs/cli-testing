import json
import shutil
import tempfile
import unittest
from pathlib import Path

import gate


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


@unittest.skipUnless(shutil.which("node"), "node resolves cli-core")
class LocalBuildLabelTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.wcat = self.root / "wirecat"
        write(self.wcat / "package.json", json.dumps({"name": "@wirecat/wirecat", "version": "3.10.33"}))
        write(self.wcat / "dist/program.js", "export {}\n")
        self.core = self.wcat / "node_modules/@wirecat/cli-core"
        self.set_core("3.10.0", "export const a = 1\n")

    def set_core(self, version: str, code: str) -> None:
        write(self.core / "package.json", json.dumps({"name": "@wirecat/cli-core", "version": version}))
        write(self.core / "dist/index.js", code)

    def label(self) -> str:
        return gate.install(str(self.wcat))[0]

    def test_same_wcat_with_another_cli_core_build_gets_a_new_label(self):
        first = self.label()
        self.assertEqual(self.label(), first)
        self.assertIn("+core-3.10.0-", first)
        self.set_core("3.10.0", "export const a = 2\n")
        self.assertNotEqual(self.label(), first)

    def test_same_wcat_with_another_cli_core_version_gets_a_new_label(self):
        first = self.label()
        self.set_core("3.10.1", "export const a = 1\n")
        self.assertNotEqual(self.label(), first)

    def test_a_linked_cli_core_checkout_is_hashed_where_it_lives(self):
        linked = self.root / "cli-core"
        shutil.move(self.core, linked)
        self.core.symlink_to(linked)
        first = self.label()
        write(linked / "dist/index.js", "export const a = 3\n")
        self.assertNotEqual(self.label(), first)

    def test_a_build_without_cli_core_stops_instead_of_sharing_a_label(self):
        shutil.rmtree(self.core)
        with self.assertRaises(SystemExit):
            self.label()


if __name__ == "__main__":
    unittest.main()

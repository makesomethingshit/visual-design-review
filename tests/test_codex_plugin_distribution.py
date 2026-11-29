"""Isolated positive/negative cases for the source-of-truth plugin mirror."""
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "sync-codex-plugin.py"
PLUGIN = "visual-design"
SKILLS = ("visual-design-planning", "visual-design-drafting", "visual-design-review")


class PluginDistributionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.create_fixture(self.root)

    def create_fixture(self, root):
        for skill in SKILLS:
            src = root / skill
            (src / "references").mkdir(parents=True)
            (src / "SKILL.md").write_text(
                "---\nname: " + skill + "\ndescription: Design work.\n---\n"
                "\n[ref](references/guide.md)\n", encoding="utf-8"
            )
            (src / "references" / "guide.md").write_text("canonical", encoding="utf-8")
        for rel in [".agents/plugins/marketplace.json",
                    "plugins/" + PLUGIN + "/.codex-plugin/plugin.json"]:
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, path)

    def packaged(self, skill, root=None):
        return (root or self.root) / "plugins" / PLUGIN / "skills" / skill

    def run_script(self, flag, root=None):
        return subprocess.run([sys.executable, str(SCRIPT), flag,
                               "--root", str(root or self.root)],
                              capture_output=True, text=True)

    def run_git(self, *args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, check=True,
                              capture_output=True, text=True)

    def make_directory_link(self, link, target):
        if os.name == "nt":
            result = subprocess.run(
                ["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(target)],
                capture_output=True, text=True
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(os.path.realpath(link), os.path.realpath(target))
        else:
            link.symlink_to(target, target_is_directory=True)

    def remove_directory_link(self, link):
        if os.name == "nt":
            link.rmdir()
        elif link.is_symlink():
            link.unlink()

    def test_sync_then_check(self):
        self.assertEqual(self.run_script("--write").returncode, 0)
        self.assertEqual(self.run_script("--check").returncode, 0)
        for skill in SKILLS:
            with self.subTest(skill=skill):
                self.assertTrue((self.packaged(skill) / "SKILL.md").is_file())

    def test_packaged_reference_links_resolve_without_repository(self):
        for skill in SKILLS:
            package = ROOT / "plugins" / PLUGIN / "skills" / skill
            self.assertTrue(package.is_dir(), skill)
            for document in package.rglob("*.md"):
                for link in re.findall(r"\]\(([^)\s]+)\)",
                                       document.read_text(encoding="utf-8")):
                    if ":" in link or link.startswith("#"):
                        continue
                    with self.subTest(document=str(document), link=link):
                        self.assertTrue((document.parent / link.split("#")[0]).is_file())

    def test_installer_packages_the_same_parts_as_the_plugin_mirror(self):
        """Both distribution paths must ship one package: SKILL.md plus the
        plugin mirror's parts, without tests or evaluation logs."""
        sync_text = SCRIPT.read_text(encoding="utf-8")
        sync_parts = re.search(r"^PARTS = \(([^)]*)\)", sync_text, re.M)
        self.assertIsNotNone(sync_parts)
        parts = {item.strip().strip('"') for item in sync_parts.group(1).split(",") if item.strip()}
        bash_text = (ROOT / "scripts/install-linux.sh").read_text(encoding="utf-8")
        bash_parts = re.search(r"^PACKAGE_PARTS=\(([^)]*)\)", bash_text, re.M)
        self.assertIsNotNone(bash_parts, "install-linux.sh must list the package parts")
        windows_text = (ROOT / "scripts/install-windows.ps1").read_text(encoding="utf-8")
        windows_parts = re.search(r"^\$packageParts = @\(([^)]*)\)", windows_text, re.M)
        self.assertIsNotNone(windows_parts, "install-windows.ps1 must list the package parts")
        for label, raw in (("install-linux.sh", bash_parts.group(1)),
                           ("install-windows.ps1", windows_parts.group(1))):
            with self.subTest(installer=label):
                listed = {item.strip().strip("'\"") for item in re.split(r"[,\s]+", raw) if item.strip()}
                self.assertIn("SKILL.md", listed)
                self.assertEqual(listed - {"SKILL.md"}, parts,
                                 f"{label} must package exactly the plugin mirror's parts")
                self.assertNotIn("tests", listed)

    def test_source_bytecode_cache_is_not_distributed(self):
        cache = self.root / SKILLS[-1] / "scripts/__pycache__/runtime.cpython-314.pyc"
        cache.parent.mkdir(parents=True)
        cache.write_bytes(b"generated bytecode")
        self.assertEqual(self.run_script("--write").returncode, 0)
        self.assertFalse((self.packaged(SKILLS[-1]) / "scripts/__pycache__").exists())
        self.assertEqual(self.run_script("--check").returncode, 0)

    def test_unsynced_source_fails(self):
        self.assertEqual(self.run_script("--write").returncode, 0)
        (self.root / SKILLS[0] / "references/guide.md").write_text("edited")
        self.assertNotEqual(self.run_script("--check").returncode, 0)

    def test_missing_reference_fails(self):
        self.assertEqual(self.run_script("--write").returncode, 0)
        (self.packaged(SKILLS[1]) / "references/guide.md").unlink()
        self.assertNotEqual(self.run_script("--check").returncode, 0)

    def test_missing_skill_source_fails(self):
        self.assertEqual(self.run_script("--write").returncode, 0)
        shutil.rmtree(self.root / SKILLS[1])
        result = self.run_script("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("canonical SKILL.md missing or symlinked", result.stderr)

    def test_invalid_marketplace_path_fails(self):
        self.assertEqual(self.run_script("--write").returncode, 0)
        path = self.root / ".agents/plugins/marketplace.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["plugins"][0]["source"]["path"] = "../outside"
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertNotEqual(self.run_script("--check").returncode, 0)

    def test_unexpected_packaged_skill_entry_fails(self):
        self.assertEqual(self.run_script("--write").returncode, 0)
        extra = (self.root / "plugins" / PLUGIN / "skills" / "visual-design-legacy"
                 / "SKILL.md")
        extra.parent.mkdir(parents=True)
        extra.write_text("---\nname: visual-design-legacy\n---\n", encoding="utf-8")
        result = self.run_script("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("packaged skills/ entries differ", result.stderr)

    def test_linked_canonical_source_dirs_rejected_without_external_changes(self):
        for component in ("root", "references", "nested"):
            with self.subTest(component=component):
                case_tmp = tempfile.TemporaryDirectory()
                root = Path(case_tmp.name)
                link = None
                try:
                    self.create_fixture(root)
                    self.assertEqual(self.run_script("--write", root).returncode, 0)
                    source = root / SKILLS[0]
                    if component == "root":
                        link = source
                        external = root / "outside-source"
                        link.rename(external)
                    else:
                        link = source / "references" / ("nested" if component == "nested" else "")
                        external = root / ("outside-nested" if component == "nested" else "outside-references")
                        if component == "nested":
                            link.mkdir()
                            (link / "extra.md").write_text("external", encoding="utf-8")
                        link.rename(external)
                    external_canary = external / "keep.txt"
                    external_canary.write_text("external canary", encoding="utf-8")
                    self.make_directory_link(link, external)
                    before = external_canary.read_bytes()
                    for mode in ("--check", "--write"):
                        with self.subTest(mode=mode):
                            result = self.run_script(mode, root)
                            self.assertNotEqual(result.returncode, 0)
                            self.assertIn("linked canonical path component", result.stderr)
                            self.assertEqual(before, external_canary.read_bytes())
                finally:
                    if link is not None:
                        self.remove_directory_link(link)
                    case_tmp.cleanup()

    def test_linked_package_ancestor_rejected_without_external_changes(self):
        self.assertEqual(self.run_script("--write").returncode, 0)
        package_parent = self.root / "plugins"
        outside = self.root / "outside-plugins"
        package_parent.rename(outside)
        sentinel = (outside / PLUGIN / "skills" / SKILLS[-1] / "keep.txt")
        sentinel.write_text("external user file", encoding="utf-8")
        before = {p.relative_to(outside): p.read_bytes()
                  for p in outside.rglob("*") if p.is_file()}
        try:
            self.make_directory_link(package_parent, outside)
            for mode in ("--check", "--write"):
                with self.subTest(mode=mode):
                    result = self.run_script(mode)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("linked package path component: plugins", result.stderr)
                    self.assertEqual(before, {p.relative_to(outside): p.read_bytes()
                                             for p in outside.rglob("*") if p.is_file()})
        finally:
            self.remove_directory_link(package_parent)

    def test_linked_package_directory_rejected_before_write(self):
        self.assertEqual(self.run_script("--write").returncode, 0)
        package_references = self.packaged(SKILLS[0]) / "references"
        external = self.root / "outside-package-references"
        package_references.rename(external)
        canary = external / "keep.txt"
        canary.write_text("external canary", encoding="utf-8")
        try:
            self.make_directory_link(package_references, external)
            result = self.run_script("--write")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("linked package path component", result.stderr)
            self.assertEqual(canary.read_text(encoding="utf-8"), "external canary")
        finally:
            self.remove_directory_link(package_references)

    def test_dangling_package_ancestor_rejected(self):
        parent = self.root / "plugins" / PLUGIN / "skills"
        missing = self.root / "missing-outside"
        missing.mkdir()
        try:
            self.make_directory_link(parent, missing)
            shutil.rmtree(missing)
            for mode in ("--check", "--write"):
                with self.subTest(mode=mode):
                    result = self.run_script(mode)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("linked package path component", result.stderr)
                    self.assertFalse(missing.exists())
        finally:
            self.remove_directory_link(parent)

    def test_unexpected_package_file_fails(self):
        self.assertEqual(self.run_script("--write").returncode, 0)
        extra = self.packaged(SKILLS[-1]) / "extra.md"
        extra.write_text("not in source", encoding="utf-8")
        self.assertNotEqual(self.run_script("--check").returncode, 0)

    def test_autocrlf_checkout_keeps_source_and_generated_runtime_files_lf(self):
        checkout = self.root / "eol-checkout"
        self.create_fixture(checkout)
        shutil.copyfile(ROOT / ".gitattributes", checkout / ".gitattributes")
        for skill in SKILLS:
            source_script = checkout / skill / "scripts/runtime.py"
            source_script.parent.mkdir(parents=True)
            source_script.write_text("print('fixture')\n", encoding="utf-8")
        self.assertEqual(self.run_script("--write", checkout).returncode, 0)

        self.run_git("init", cwd=checkout)
        self.run_git("config", "core.autocrlf", "true", cwd=checkout)
        self.run_git("add", "--all", cwd=checkout)
        tracked = self.run_git("ls-files", "-z", cwd=checkout).stdout.split("\0")
        for rel in tracked:
            if rel:
                (checkout / rel).unlink()
        self.run_git("checkout-index", "--all", "--force", cwd=checkout)

        files = []
        for skill in SKILLS:
            files.extend([
                skill + "/SKILL.md",
                skill + "/references/guide.md",
                skill + "/scripts/runtime.py",
                "plugins/" + PLUGIN + "/skills/" + skill + "/SKILL.md",
                "plugins/" + PLUGIN + "/skills/" + skill + "/references/guide.md",
                "plugins/" + PLUGIN + "/skills/" + skill + "/scripts/runtime.py",
            ])
        for rel in files:
            with self.subTest(path=rel):
                data = (checkout / rel).read_bytes()
                self.assertNotIn(b"\r", data)


if __name__ == "__main__":
    unittest.main()

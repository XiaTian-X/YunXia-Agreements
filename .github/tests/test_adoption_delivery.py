"""Check working release materials in packages produced by the pinned tool."""
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlsplit
import zipfile


ROOT = Path(__file__).resolve().parents[2]
AGREEMENT = ROOT / "agreements/yunxia-license"
TOOL = ROOT / ".yunxia-tool"
FIXTURE = "guide-delivery-fixture"
PAYLOAD = {"LICENSE.md", "adoption.md", "notes.md", "review.json"}


def anchors(markdown):
    ids = set(re.findall(r'<a\s+(?:name|id)=["\']([^"\']+)["\']', markdown))
    headings = set()
    for title in re.findall(r"^#{1,6}\s+(.+)$", markdown, re.MULTILINE):
        slug = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
        anchor = slug
        index = 0
        while anchor in headings:
            index += 1
            anchor = f"{slug}-{index}"
        headings.add(anchor)
    return ids | headings


def prose(document):
    text = document.read_text(encoding="utf-8")
    return re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", text,
                  flags=re.MULTILINE | re.DOTALL)


def broken_links(document, root):
    text = prose(document)
    targets = re.findall(r"\]\(\s*(<[^>]+>|[^)\s]+)", text)
    targets += re.findall(r"^\s{0,3}\[[^\]]+\]:\s*(<[^>]+>|\S+)", text, re.MULTILINE)
    targets += re.findall(r'<(?:a|img)\b[^>]*\s(?:href|src)=["\']([^"\']+)["\']', text)
    errors = []
    for target in targets:
        url = urlsplit(target.strip("<>"))
        if url.scheme in ("https", "http", "mailto") or (not url.scheme and url.netloc):
            continue
        path = unquote(url.path)
        file = (document.parent / path).resolve() if path else document
        if url.scheme or Path(path).is_absolute() or not file.is_relative_to(root) or not file.exists():
            errors.append(target)
        elif url.fragment and (not file.is_file() or unquote(url.fragment) not in anchors(prose(file))):
            errors.append(target)
    return errors


def review_fixture(repo, guide, terms, notes):
    from yunxia import lifecycle

    subprocess.run(["git", "init", "--quiet", "-b", "main", str(repo)], check=True)
    for key, value in (("user.name", "Fixture"), ("user.email", "fixture@example.test"),
                       ("commit.gpgsign", "false"), ("core.hooksPath", "/dev/null")):
        subprocess.run(["git", "config", key, value], cwd=repo, check=True)
    subprocess.run(["git", "remote", "add", "origin", "https://github.com/fixture/repository.git"],
                   cwd=repo, check=True)
    policy = json.loads((ROOT / "repository.json").read_bytes())["versioning"]
    (repo / "repository.json").write_text(json.dumps({
        "format_version": 1, "repository_id": FIXTURE, "migration": None,
        "versioning": policy,
    }))
    lifecycle.create(repo, FIXTURE, "Fixture", "Isolated package test only", terms, "auto")
    folder = repo / "agreements" / FIXTURE
    (folder / "adoption.md").write_bytes(guide)
    notes_path = folder / "release-notes.md"
    notes_path.write_bytes(notes)
    metadata_path = folder / "agreement.json"
    metadata = json.loads(metadata_path.read_bytes())
    metadata["review_dependencies"] = [notes_path.relative_to(repo).as_posix()]
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    info = lifecycle.inspect(repo, FIXTURE)
    decision = {"date": "2026-11-22", "basis": "Fictional test fixture only"}
    lifecycle.review(repo, FIXTURE, dict(decision, source_sha256=info["source_sha256"],
                                         reviewer="Fixture", decision="approved", open_issues=[]))
    subprocess.run(["git", "add", "--all"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "Fictional fixture"], cwd=repo, check=True)
    return decision


class GuideDelivery(unittest.TestCase):
    def assert_documents_resolve(self, directory):
        names = ["adoption.md", "LICENSE.md"]
        if (directory / "notes.md").exists():
            names.append("notes.md")
        for name in names:
            with self.subTest(document=name, directory=directory.name):
                self.assertEqual(broken_links(directory / name, directory), [])

    def test_glossary_defines_six_terms_with_local_clause_links(self):
        terms = (AGREEMENT / "LICENSE.md").read_text(encoding="utf-8")
        glossary = terms.split("## 名词解释\n", 1)[1].split("\n## ", 1)[0]
        rows = [line for line in glossary.splitlines() if line.startswith("| **")]
        self.assertCountEqual(
            [line.split("**")[1] for line in rows],
            ["许可人", "许可内容", "独立实现", "交付", "再许可", "独立备选许可"],
        )
        for row in rows:
            _, _, explanation, links, _ = row.split("|")
            self.assertTrue(explanation.strip())
            self.assertRegex(links, r"\[第 [1-9] 节\]\(#[^)]+\)")
        self.assertEqual(broken_links(AGREEMENT / "LICENSE.md", AGREEMENT), [])

    def test_document_links_in_protocol_repository(self):
        files = subprocess.check_output(["git", "ls-files", "-z", "*.md"], cwd=ROOT)
        for rel in files.decode().rstrip("\0").split("\0"):
            with self.subTest(document=rel):
                self.assertEqual(broken_links(ROOT / rel, ROOT), [])

    def test_git_preserves_reviewed_and_latest_notes_bytes(self):
        notes = b"Reviewed release notes\r\n"
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            subprocess.run(["git", "init", "--quiet"], cwd=repo, check=True)
            (repo / ".gitattributes").write_bytes((ROOT / ".gitattributes").read_bytes())
            git = ["git", "-c", "core.autocrlf=true", "-c", "core.attributesFile=/dev/null"]
            for name in ("release-notes.md", "latest/notes.md"):
                path = AGREEMENT.relative_to(ROOT) / name
                with self.subTest(path=path):
                    (repo / path).parent.mkdir(parents=True, exist_ok=True)
                    (repo / path).write_bytes(notes)
                    subprocess.run([*git, "add", "--", path], cwd=repo, check=True)
                    staged = subprocess.check_output([*git, "show", ":" + path.as_posix()], cwd=repo)
                    self.assertEqual(staged, notes)

    def test_rejects_missing_file_fragment_and_escape(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            guide = root / "adoption.md"
            guide.write_text("[missing](no.md) [section](#gone) [escape](../) [ok](LICENSE.md)\n"
                             "[valid](notes.md#details) [broken](notes.md#absent)\n")
            (root / "notes.md").write_text("## Details\n")
            (root / "LICENSE.md").write_text("Test only.\n")
            self.assertEqual(broken_links(guide, root), ["no.md", "#gone", "../", "notes.md#absent"])

    def test_guide_in_a_standalone_draft_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            draft = Path(folder).resolve() / "draft-preview"
            draft.mkdir()
            for name in ("LICENSE.md", "adoption.md"):
                (draft / name).write_bytes((AGREEMENT / name).read_bytes())
            self.assert_documents_resolve(draft)
            guide = (draft / "adoption.md").read_text(encoding="utf-8")
            examples = guide.split('<a id="scope-statements"></a>', 1)[1]
            table = next(block for block in examples.split("\n\n") if block.startswith("|"))
            rows = {}
            for line in table.splitlines()[2:]:
                purpose, statement = (cell.strip() for cell in line.strip("|").split("|"))
                rows[purpose] = statement
            self.assertEqual(set(rows), {"项目", "知识内容", "贡献", "独立备选许可"})
            for purpose, statement in rows.items():
                with self.subTest(statement=purpose):
                    self.assertRegex(statement, r"［[^］]*(?:主体|授权人)[^］]*］")
                    self.assertRegex(statement, r"［[^］]*日期[^］]*］")

    def test_guide_survives_candidate_and_each_delivery_channel(self):
        lock = json.loads((ROOT / "toolchain.lock.json").read_bytes())
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=TOOL,
                                                 text=True).strip(), str(TOOL))
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=TOOL,
                                                 text=True).strip(), lock["commit"])
        sys.path.insert(0, str(TOOL / "tooling/src"))
        self.addCleanup(sys.path.remove, str(TOOL / "tooling/src"))
        from yunxia import calendar_versions, lifecycle, publication
        from yunxia.catalog import Catalog
        from yunxia.common import CatalogError

        guide = (AGREEMENT / "adoption.md").read_bytes()
        terms = (AGREEMENT / "LICENSE.md").read_bytes()
        notes_path = AGREEMENT / "release-notes.md"
        notes = notes_path.read_bytes()
        reviewed = lifecycle.inspect(ROOT, AGREEMENT.name)["source_snapshot"]["dependencies"]
        self.assertEqual(reviewed[notes_path.relative_to(ROOT).as_posix()], hashlib.sha256(notes).hexdigest())
        self.assertNotRegex(terms.decode("utf-8"), r"(?m)^版本[：:]\s*0\.9\.3\s*[（(]审阅草案[）)]")
        # Straddle midnight in Shanghai without changing the host clock.
        before_midnight = datetime(2026, 11, 22, 15, 59, tzinfo=timezone.utc)
        after_midnight = datetime(2026, 11, 22, 16, 1, tzinfo=timezone.utc)
        digest = hashlib.sha256(terms).hexdigest()
        rc = "2026.11.22-rc.1"
        formal = "2026.11.23"
        for channel in ("local", "zip"):
            with self.subTest(channel=channel), tempfile.TemporaryDirectory() as folder:
                sandbox = Path(folder).resolve()
                repo = sandbox / "repo"
                with patch.object(calendar_versions, "now", return_value=before_midnight):
                    decision = review_fixture(repo, guide, terms, notes)
                    with self.assertRaises(CatalogError) as rejected:
                        lifecycle.freeze(repo, FIXTURE, None, "Other notes from the same release folder.")
                    self.assertEqual(rejected.exception.code, "REVIEWED_NOTES_MISMATCH")
                    self.assertEqual(subprocess.check_output(["git", "tag", "--list"], cwd=repo), b"")
                    self.assertFalse(list((repo / "registry" / FIXTURE).glob("*.json")))
                    ref = lifecycle.freeze(repo, FIXTURE, None, notes.decode("utf-8"))["frozen"]
                    candidate = Catalog(repo).resolve(ref)
                dependency = f"agreements/{FIXTURE}/release-notes.md"
                reviewed_digest = candidate["review"]["source_snapshot"]["dependencies"][dependency]
                self.assertEqual(reviewed_digest, hashlib.sha256(notes).hexdigest())
                self.assertEqual(candidate["files"]["notes.md"], reviewed_digest)
                latest = repo / "agreements" / FIXTURE / "latest"
                self.assertFalse(latest.exists())
                self.assertEqual(set(candidate["files"]), PAYLOAD)
                self.assertEqual(set(candidate["_payload"]), PAYLOAD | {"release.json"})
                stage = sandbox / "candidate"
                stage.mkdir()
                for name, data in candidate["_payload"].items():
                    (stage / name).write_bytes(data)
                with self.subTest(material="candidate"):
                    record = json.loads((stage / "release.json").read_bytes())
                    self.assertEqual((record["agreement_id"], record["version"], record["sha256"]),
                                     (FIXTURE, rc, digest))
                    self.assertEqual((stage / "LICENSE.md").read_bytes(), terms)
                    self.assertEqual((stage / "adoption.md").read_bytes(), guide)
                    self.assertEqual((stage / "notes.md").read_bytes(), notes)
                    self.assert_documents_resolve(stage)

                publish = dict(decision, confirmed_by="Fixture", candidate_sha256=candidate["_package_sha256"])
                delivery = sandbox / "delivery"
                with patch.object(calendar_versions, "now", return_value=after_midnight):
                    if channel == "local":
                        lifecycle.publish(repo, FIXTURE, rc, None, delivery, publish)
                    else:
                        _, assets = publication.prepare(repo, FIXTURE, rc, None, "github-release",
                                                        "fixture/repository", publish)
                        self.assertFalse(latest.exists())
                        archive_name = f"{FIXTURE}-{formal}.zip"
                        self.assertEqual(set(assets), {archive_name})
                        with zipfile.ZipFile(io.BytesIO(assets[archive_name])) as archive:
                            self.assertCountEqual(archive.namelist(), PAYLOAD | {"manifest.json"})
                            archive.extractall(delivery)
                self.assertEqual({p.name for p in delivery.iterdir()}, PAYLOAD | {"manifest.json"})
                manifest = json.loads((delivery / "manifest.json").read_bytes())
                self.assertEqual(manifest["agreement"], {"agreement_id": FIXTURE, "version": formal,
                                                         "sha256": digest})
                self.assertEqual(manifest["files"], {
                    name: hashlib.sha256((delivery / name).read_bytes()).hexdigest() for name in PAYLOAD
                })
                self.assertEqual(manifest["files"]["notes.md"], reviewed_digest)
                self.assertEqual((delivery / "LICENSE.md").read_bytes(), terms)
                self.assertEqual((delivery / "adoption.md").read_bytes(), guide)
                self.assertEqual((delivery / "notes.md").read_bytes(), notes)
                self.assert_documents_resolve(delivery)
                if channel == "local":
                    self.assertEqual({p.name: p.read_bytes() for p in latest.iterdir()},
                                     {p.name: p.read_bytes() for p in delivery.iterdir()})
                    self.assert_documents_resolve(latest)

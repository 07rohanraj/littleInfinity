from __future__ import annotations

import unittest
from pathlib import Path


class IgDb025SchemaScaffoldTests(unittest.TestCase):
    def test_migration_file_exists_and_mentions_core_tables(self):
        p = Path("backend/migrations/versions/20261204_000001_ig_db_025_scaffold_vault_tables.py")
        self.assertTrue(p.exists())
        txt = p.read_text(encoding="utf-8")
        for name in [
            "source_accounts",
            "actors",
            "actor_aliases",
            "import_batches",
            "source_files",
            "source_records",
            "source_evidences",
            "supported_observations",
            "collection_snapshots",
            "collection_members",
            "media_references",
            "review_corrections",
        ]:
            self.assertIn(name, txt)

    def test_design_doc_mentions_contrasting_source(self):
        p = Path("opencode/IG_DB_025_DESIGN.md")
        self.assertTrue(p.exists())
        txt = p.read_text(encoding="utf-8").lower()
        self.assertIn("contrasting", txt)
        self.assertIn("synthetic_notes_doc_v1", txt.lower())
        self.assertIn("supported_observation", txt.lower())
        self.assertIn("not forced into", txt.lower())


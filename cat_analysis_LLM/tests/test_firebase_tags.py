"""Offline tests with no credentials or Firestore connection."""
import unittest

from tools.firebase_tags import compare, merge, validate


class TagReviewTests(unittest.TestCase):
    def review(self, tags, **kwargs):
        return compare("abc", dict(name="Sample", description="", **kwargs),
                       dict(name="Sample", tags=tags), {"thresholds": {"Rice": 8, "Spices": 9}})

    def test_selective_replacement(self):
        row = self.review(["On Sale", " Spices ", "Organic", "Snacks"],
                          targets={"Rice": ["Rice"], "Spices": []})
        self.assertEqual(row["after"], ["On Sale", "Organic", "Snacks", "Rice"])

    def test_no_reordering(self):
        row = self.review(["Rice", "Organic"], targets={"Rice": ["Rice"], "Spices": []})
        self.assertEqual(row["status"], "unchanged")

    def test_skip_invalid(self):
        self.assertEqual(self.review("Rice", targets={})["status"], "invalid tags")
        with self.assertRaises(ValueError):
            validate(["On Sale"])

    def test_restore_preserves_later_categories(self):
        row = self.review(["Rice", "Snacks"], expected={"Rice": ["Rice"]}, targets={"Rice": []})
        self.assertEqual(row["after"], ["Snacks"])
        conflict = self.review(["Snacks"], expected={"Rice": ["Rice"]}, targets={"Rice": []})
        self.assertEqual(conflict["status"], "restore conflict")

    def test_restore_original_spelling(self):
        self.assertEqual(merge(["Rice", "rice"], {"Rice": [" RICE "]}), [" RICE "])

    def test_incremental_preview(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from tools import firebase_tags as tags
        from tools.prepare_tags import prepare

        with TemporaryDirectory() as tmp, patch.object(tags, "review") as review:
            folder = Path(tmp) / "overnight_E_test"
            folder.mkdir()
            out = Path(tmp) / "uploads"
            rows = [dict(id=i, name=i, scores={"Rice": 9}) for i in "abc"]
            batch = folder / "batch_00000_E_test.json"
            batch.write_text(json.dumps(dict(config={}, results=rows[:2])))
            with patch.object(tags, "OUT", out):
                def preview(limit=8):
                    export = folder / "inventory.json"
                    prepare(folder, {"Rice": limit}, export)
                    tags.preview_upload(None, export)
                    return list(review.call_args.args[1]) if review.called else []

                self.assertEqual(preview(), ["a", "b"])
                meta = dict(review.call_args.args[2], project=tags.PROJECT)
                run = out / "first"
                run.mkdir(parents=True)
                (run / "backup.json").write_text(json.dumps(dict(meta=meta, rows={i: dict(name=i, description="", after=["Rice"]) for i in "abc"})))
                receipt = run / "results.json"
                receipt.write_text(json.dumps(dict(a="applied", b="conflict")))
                (folder / "complete.json").write_text(json.dumps(dict(products=rows)))
                self.assertEqual(preview(), ["b", "c"])
                self.assertEqual(preview(9), ["a", "b", "c"])
                receipt.write_text(json.dumps(dict.fromkeys("abc", "applied")))
                review.reset_mock()
                preview()
                review.assert_not_called()
                data = tags.read_json(folder / "inventory.json")
                data["products"][0]["tags"] = []
                with patch.object(tags, "applied_ids", return_value=set()), patch.object(
                        tags, "read_json", side_effect=[data, {"Rice": ""}]):
                    tags.preview_upload(None, folder / "inventory.json")
                    self.assertEqual(review.call_args.args[1]["a"]["targets"], {"Rice": []})
                del data["products"][0]["tags"]
                with patch.object(tags, "read_json", side_effect=[data, {"Rice": ""}]):
                    with self.assertRaises(ValueError):
                        tags.preview_upload(None, folder / "inventory.json")


class ConnectionTests(unittest.TestCase):
    def test_explicit_key(self):
        from unittest.mock import patch
        from tools import firebase_tags as tags

        with patch("google.cloud.firestore.Client") as client:
            db = tags.connect(__file__)
            client.from_service_account_json.assert_called_once_with(__file__, project=tags.PROJECT)
            self.assertIs(db, client.from_service_account_json.return_value)
            with self.assertRaises(FileNotFoundError):
                tags.connect(__file__ + ".missing")
            client.assert_not_called()

    def test_default_credentials(self):
        from unittest.mock import patch
        from google.auth.exceptions import DefaultCredentialsError
        from tools import firebase_tags as tags

        with patch("google.cloud.firestore.Client") as client:
            self.assertIs(tags.connect(), client.return_value)
            client.assert_called_once_with(project=tags.PROJECT)
            client.side_effect = DefaultCredentialsError("missing")
            with self.assertRaisesRegex(RuntimeError, "CREDENTIALS_FILE"):
                tags.connect()


class UploadProgressTests(unittest.TestCase):
    def test_resume_progress(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock, patch
        from tools import firebase_tags as tags

        db = Mock(project=tags.PROJECT)
        run = "a" * 32
        docs = [{"row": {"id": "a"}, "result": "applied"},
                {"row": {"id": "b"}}, {"row": {"id": "c"}}]
        meta = dict(status="ready", categories=["Rice"])
        events = []
        with TemporaryDirectory() as tmp, patch.object(tags, "OUT", Path(tmp)), \
                patch.object(tags, "load_backup", return_value=(meta, docs)), \
                patch("google.cloud.firestore.transactional") as transaction:
            transaction.return_value.side_effect = ["conflict", "applied"]
            status = tags.apply(db, run, confirm=f"APPLY {tags.PROJECT} {run}",
                                operator="test", progress=lambda *event: events.append(event))
        self.assertEqual(status, "conflicts")
        self.assertEqual(transaction.return_value.call_count, 2)
        updates = [e for e in events if e[0] == "Processing"]
        self.assertEqual([e[1] for e in updates], [1, 2, 3])
        self.assertIsNone(updates[0][-1])
        self.assertGreaterEqual(updates[1][-1], 0)
        self.assertEqual(events[-1], ("conflicts", 3, 3, 2, None))

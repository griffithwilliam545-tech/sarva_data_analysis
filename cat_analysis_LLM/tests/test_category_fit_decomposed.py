import unittest
from unittest.mock import patch, Mock
from tempfile import TemporaryDirectory
from pathlib import Path
from tools import workflow as w


class WorkflowTests(unittest.TestCase):
    def test_inventory_benchmark(self):
        records = w.read(w.ROOT / 'data/benchmark.json')
        self.assertEqual(len(records), 50)
        self.assertEqual(len({row['id'] for row in records}), 50)
        self.assertEqual(sum(row['sample'] == 'original' for row in records), 18)
        rows = [row for row in records if row['sample'] == 'inventory']
        self.assertEqual(len(rows), 32)
        self.assertEqual(len({row['id'] for row in rows}), len(rows))
        self.assertEqual({tag for row in rows for tag in row['expected']},
                         set(w.read(w.ROOT / 'prompts/tags_and_def.json')))
        self.assertTrue(any(not row['expected'] for row in rows))
        self.assertTrue(any(len(row['expected']) > 1 for row in rows))

    def test_scores(self):
        self.assertEqual(w.total(None), 0)
        self.assertEqual(w.total(w.LIMITS), 10)
        self.assertEqual(w.total(dict(identity=2, use=1, expectation=1, form=1)), 5)
        for value in (-1, 5, True, 2.5):
            with self.assertRaises(ValueError):
                w.total(dict(w.LIMITS, identity=value))

    def test_direct(self):
        for row in [{}, {"Rice": 11}, {"Rice": True}]:
            with self.assertRaises(ValueError):
                w.parse(row, {"Rice": ""}, "direct")

    def test_breakdown(self):
        hit = dict(category="Rice", **w.LIMITS)
        tags = {"Rice": "", "Dairy": ""}
        self.assertEqual(w.parse({"matches":[hit]}, tags, "decomposed")["scores"], {"Rice":10,"Dairy":0})
        with self.assertRaises(ValueError):
            w.parse({"matches":[hit,hit]}, tags, "decomposed")

    def test_threshold(self):
        rows = [{"scores":{"Rice":5,"Spices":0}, "expected":["Rice"], "seconds":1},
                {"scores":{"Rice":1,"Spices":0}, "expected":[], "seconds":1}]
        self.assertEqual(w.metrics(rows, 50)["exact"], 2)
        self.assertEqual(w.metrics(rows, 60)["missed"], 1)
        with self.assertRaises(ValueError):
            w.metrics([{"scores":{"Rice":10}}])

    def test_resume_and_prompt(self):
        with TemporaryDirectory() as tmp, patch.object(w,"ROOT",Path(tmp)), patch.object(w,"Client") as client:
            w.save(w.ROOT/"prompts/tags_and_def.json", {"Rice":"Rice grains"})
            (w.ROOT/"prompts/category_fit_direct.txt").write_text("Classify")
            client.return_value.generate.return_value = Mock(response='{"Rice":9}')
            items = [{"name":"Rice","expected":["Rice"],"tags":["old"],"id":"1"}]
            w.run("C",items,progress=None)
            w.run("C",items,progress=None)
            generate = client.return_value.generate
            generate.assert_called_once()
            self.assertEqual(w.json.loads(generate.call_args.kwargs["prompt"]), {"name":"Rice","description":""})
            self.assertIs(generate.call_args.kwargs["think"], False)
            w.run("E",items,progress=None)
            self.assertIs(generate.call_args.kwargs["think"], True)


    def test_overnight_resume(self):
        from tools import overnight as o
        with TemporaryDirectory() as tmp, patch.object(w, "ROOT", Path(tmp)), patch.object(o, "ROOT", Path(tmp)), patch.object(w, "Client") as client, patch.object(o, "keep_awake"):
            w.save(w.ROOT/"prompts/tags_and_def.json", {"Rice":"Rice grains"})
            (w.ROOT/"prompts/category_fit_decomposed.txt").write_text("Classify")
            items = [dict(id=str(i), name="Rice") for i in range(105)]
            generate = client.return_value.generate
            reply = Mock(response='{"matches":[]}')
            generate.side_effect = [reply]*102 + [KeyboardInterrupt()]
            with self.assertRaises(KeyboardInterrupt):
                o.score_inventory(items, Mock())
            folder = next((w.ROOT/"output").iterdir())
            self.assertEqual(w.read(folder/"snapshot.json")["completed"], 100)
            self.assertFalse((folder/"complete.json").exists())
            generate.side_effect = None
            generate.return_value = reply
            result = o.score_inventory(items, Mock())
            self.assertEqual(generate.call_count, 106)
            self.assertEqual(len(w.read(result)["products"]), 105)

    def test_overnight_e(self):
        from tools import overnight as o
        with TemporaryDirectory() as tmp, patch.object(w, "ROOT", Path(tmp)), patch.object(o, "ROOT", Path(tmp)), patch.object(w, "Client") as client, patch.object(o, "keep_awake"):
            w.save(w.ROOT/"prompts/tags_and_def.json", {"Rice":"Rice grains"})
            (w.ROOT/"prompts/category_fit_direct.txt").write_text("Direct scoring")
            generate = client.return_value.generate
            generate.return_value = Mock(response='{"Rice":9}')
            items = [dict(id="1", name="Rice")]
            result = o.score_inventory(items, Mock(), experiment="E")
            o.score_inventory(items, Mock(), experiment="E")
            generate.assert_called_once()
            args = generate.call_args.kwargs
            self.assertEqual(args["model"], "qwen3:8b")
            self.assertIs(args["think"], True)
            self.assertEqual(args["options"]["temperature"], 0)
            custom = o.score_inventory(items, Mock(), experiment="E", model="custom:latest")
            self.assertNotEqual(custom.parent, result.parent)
            self.assertEqual(generate.call_args.kwargs["model"], "custom:latest")
            self.assertIsNone(generate.call_args.kwargs["think"])
            o.score_inventory(items, Mock(), experiment="E", model="custom:latest")
            self.assertEqual(generate.call_count, 2)
            other = o.score_inventory(items, Mock(), experiment="E", model="custom:latest", thinking=True)
            self.assertNotEqual(other.parent, custom.parent)
            self.assertTrue(generate.call_args.kwargs["think"])
            for preset, config in w.EXPERIMENTS.items():
                self.assertEqual(o.scoring_settings(preset), config)
            self.assertTrue(result.parent.name.startswith("overnight_E_"))
            self.assertEqual(w.read(result)["experiment"], "E")
            self.assertEqual(w.read(result)["products"][0]["scores"], {"Rice":9})

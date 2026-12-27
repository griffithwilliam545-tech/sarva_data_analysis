# Sarva category lab

Open [CategoryLab.ipynb](CategoryLab.ipynb) in VS Code with the Jupyter extension. Pick the Python kernel that has the packages in requirements.txt. For a new environment, run `python -m pip install -r requirements.txt`. Start Ollama locally and verify `ollama list` shows llama3.2:latest and qwen3:8b.

1. Run the notebook from the top. A and B use Llama. C and D use Qwen with thinking off. Add E and F to EXPERIMENT_IDS for Qwen with thinking on. In each pair the first run uses direct scoring, the second adds four component scores.
2. Review exact matches, extra and missing labels, timing and score distributions. Move the threshold to compare results without rescoring. The default `BENCHMARK = 'combined'` scores 50 products and reports each sample separately. Choose `'original'` for the 18 prompt development examples or `'inventory'` for the [32 additional products](data/benchmark_inventory.json) selected from the local snapshot to cover all 17 categories. Labels are provisional. This sample tests coverage and does not estimate the frequency of errors across the catalog.
3. Set RUN_PILOT to True in section 5 to score 50 real items with the chosen PILOT_RUN. Supply your own data/inventory.json for pilot and overnight runs. Inventory and scores are excluded from Git. To replace it, use a JSON array or an object with a products list. Supply a unique id or document_id, name and optional description. Only the name and description go to local Ollama.
4. Use the pilot slider to review assignments. Turn on EXPORT in section 6 for a dated JSON proposal. No database connection or upload code is required.

Edit [definitions](prompts/allowed_tags.json) to change the scoring criteria. The [guide](prompts/category_guide.md) is a readable copy. Direct scoring uses [this prompt](prompts/category_fit_10.txt). Decomposition uses [this prompt](prompts/category_fit_decomposed.txt). Items omitted from the decomposition response get zero.

Checkpoints in output are keyed by inputs and configuration. Run one notebook at a time. Rerun a cell to resume after interruption. If you replace an Ollama model under the same tag, move its old checkpoint aside before rerunning. Timing includes startup and retries. Review a separate labeled sample before choosing a final threshold.

Run `python -m unittest discover -s tests` from this folder for offline tests.

## Overnight inventory scoring

Open [Overnight_E.ipynb](Overnight_E.ipynb) for Qwen 3 8B with thinking enabled and direct scoring. Allow 13 to 14 hours. The earlier [D notebook](Overnight_D.ipynb) uses separate checkpoints. Run setup, then set START_OVERNIGHT to True and execute the last cell when ready. Keep Ollama and the kernel running. Resume with the same inputs and model. Each product is checkpointed inside `output/overnight_E_*/`. The file `snapshot.json` is updated every 100 products and at the end. Only `complete.json` confirms all IDs were scored. Keep the checkpoint files until the run is complete.

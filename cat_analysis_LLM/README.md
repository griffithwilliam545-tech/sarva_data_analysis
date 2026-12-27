## Notebook workflow

1. [A_Prompt_and_Model_Testing](workflow/A_Prompt_and_Model_Testing.ipynb) (optional)
2. [B_Full_Model_Run](workflow/B_Full_Model_Run.ipynb)
3. [C_Quick_Tag_Check](workflow/C_Quick_Tag_Check.ipynb) (optional) - Filter proposed tags by category or product name before export. Use the same source and threshold as D.
4. [D_Prepare_Tags](workflow/D_Prepare_Tags.ipynb)
5. [E_Upload_Tags](workflow/E_Upload_Tags.ipynb)

Run notebooks from the workflow folder. Data, prompts, outputs and backups stay in the project folder.

## Installation

From `cat_analysis_LLM`, run `python -m pip install -r requirements/base.txt` for scoring and tag preparation. For Firebase uploads, `python -m pip install -r requirements/upload.txt` includes the base dependencies.

# data (folder)
- Contains practice questions for the model 

# prompts (folder)
contains
- Definition of categories
- What information a model can use to pick a category
- Examples
- How the model should score

# A_Prompt_and_Model_Testing.ipynb

We use the practice question to test accuracy and times on different models, and different scoring methods. Using different prompts could also be tested here.

Goal is to pick a model, prompt, and scoring methods that will be used for the full run.

# B_Full_Model_Run.ipynb

This is the full run. It will save progress in the middle, if multiple session or needed. outputs are sent to an output folder (output folder is set to .gitignore).

Output is each item with a score with respect to each category

# D_Prepare_Tags.ipynb

A threshold is set here to determine what score is necessary to apply the category tag to the data

# E_Upload_Tags.ipynb

Upload data to the inventory (firebase)

Can also restore a backup (found in the tag_backups collection)





## Optional Firestore uploads and restores

Requiremnts:
- Firebase configurations
- Inventory data with tags(if uploading)
- 

Uploading and restores

Open [E_Upload_Tags.ipynb](workflow/E_Upload_Tags.ipynb) with Python 3.10+
and install dependencies with `python -m pip install -r requirements/upload.txt`.
For `desi-bazaar-a1dd8`, keep your service-account JSON outside the repository.
Create `cat_analysis_LLM/.env` with a single line pointing to the file, for example

```dotenv
GOOGLE_APPLICATION_CREDENTIALS=C:/keys/service-account.json
```

The environment variable takes precedence over the ignored local file. With
neither configured, the notebook uses Google Application Default Credentials.
Rerun setup after editing the file. Never paste key contents into the notebook.
Clear saved outputs before publishing.

Preview needs read access. Applying requires trusted IAM access
to read/update inventory and read/create/update tag_backups and its products
subcollections. Server clients bypass client rules. Verify backup access is
restricted before use. No permissions are configured by this notebook.

1. Run [B_Full_Model_Run.ipynb](workflow/B_Full_Model_Run.ipynb) to score products, then
   [D_Prepare_Tags.ipynb](workflow/D_Prepare_Tags.ipynb) to assign tags locally. Set
   `THRESHOLD` there (default 8, inclusive). Preparation uses complete.json
   when present, otherwise all saved checkpoints including partial batches,
   then snapshot.json as a fallback. Invalid scores are skipped.
   Rerun preparation as new results arrive. It replaces the ignored
   `output/tagged_inventory.json` file. Check the export succeeded before preview.

   E_Upload_Tags reads that file directly. Other prepared files can use this format

   ```json
   {"categories":["Rice","Spices"],"products":[
     {"id":"example","name":"Basmati Rice","description":"","tags":["Rice"]}
   ]}
   ```

   Each product lists its desired tags within the managed categories.
   Here Rice is included and Spices removed. An empty list clears all managed
   tags for that product. Unrelated tags and products outside the file stay
   untouched. Keep uploads/ for incremental previews. Matching applied rows
   are skipped. Resume interrupted operations with their original ID first.
2. Preview reads live inventory by document ID. Review uploads/<run ID>/review.xlsx
   for skips, proposed tags and changes. Missing documents, changed product text, malformed
   live tags are skipped. Keep backup.json private and intact.
3. Enter your operator label, reviewed ID and `APPLY desi-bazaar-a1dd8 <run ID>`
   replacing the placeholder with that ID. Clear these values after use. Reads and
   writes may incur charges. The tool verifies tag_backups/<run ID>/products first.
   Each transaction records its outcome and updates tags, tags_lc, updated_at
   (server commit), updated_at_ts and updated_at_date (server read time, store
   timezone defaults to America/New_York). Changed text or tags cause a conflict.
   Check results.json and preview again for conflicts. Run one operation at a time.
   Interrupted runs can be partially applied. Resume with the same ID. Preparing
   requires the original local backup.json. Ready runs can resume from Firestore.
4. Any authorized operator can use MODE = "list" to find a finished or conflicts
   run, then MODE = "restore" with BACKUP_ID and optional RESTORE_CATEGORIES.
   No original local files are needed. Only applied changes are eligible. Later
   unrelated tags survive. A mismatch in any targeted group skips that product.
   Review the workbook and apply the new ID. Restores create reversible backups
   and fresh timestamps. Restored tags may appear in a different order.

This folder contains three Excel audits of Sarva's inventory and orders.

# final_version_audits

The completed Excel reports are saved here.

# FirebaseData

- [BaselineReport.ipynb](FirebaseData/BaselineReport.ipynb) checks for missing barcodes, names, and images in the master and store inventories.
- [Quality_perStore.ipynb](FirebaseData/Quality_perStore.ipynb) breaks down missing product information by store.
- [Orders.ipynb](FirebaseData/Orders.ipynb) summarizes orders by vendor and shows items ordered more than once.

To refresh a report, close its Excel file, open the matching notebook in Jupyter, and select **Run All**. This replaces the existing report. You'll need Google Application Default Credentials with Firestore read access.

# FirebaseData/tools

The notebooks use these Python files and the Excel template to calculate totals, create charts, and format the reports.

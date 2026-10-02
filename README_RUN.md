# WiCSE Week 1 Dataset Demo

Recommended environment: VS Code + Python 3.11 or newer.

Folder structure:

wicse-project/
├── data/
│   ├── transactions_900k.csv.gz
│   ├── customers.csv
│   ├── cards.csv
│   ├── merchants.csv
│   ├── anomaly_ground_truth.csv
│   └── validation_report.csv
├── scripts/
│   ├── 01_inspect_dataset.py
│   ├── 02_customer_analysis.py
│   ├── 03_show_anomaly.py
│   └── 04_validate_dataset.py
└── requirements.txt

Setup:
1. Create the folders above.
2. Put the downloaded dataset files into data/.
3. Put the scripts into scripts/.
4. Open the wicse-project folder in VS Code.
5. Open a terminal in VS Code.
6. Create a virtual environment.

Windows:
py -m venv .venv
.venv\Scripts\activate

macOS/Linux:
python3 -m venv .venv
source .venv/bin/activate

7. Install dependencies:
pip install -r requirements.txt

8. Run:
python scripts/01_inspect_dataset.py
python scripts/02_customer_analysis.py
python scripts/03_show_anomaly.py
python scripts/04_validate_dataset.py

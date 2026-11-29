# Machine Learning Methodology

Datasets: synthetic `sample_flows.csv` (CICIDS/UNSW-style), plus optional real CICIDS2017/UNSW-NB15 CSVs.

Preprocessing: column alias resolution, protocol encoding, numeric feature selection, train/test split (80/20, stratified).

Models:
- RandomForestClassifier for attack classification
- IsolationForest for anomaly detection

Evaluation (synthetic 2000 rows):
- Binary anomaly: accuracy 0.885, precision 0.907, recall 0.704, F1 0.793, FPR 0.033
- Multiclass attack: accuracy 0.665; minority classes underperform due to limited features and class imbalance

Risk score: anomaly/attack -> 0.5 + 0.5*confidence; benign -> low score.

Limitations: synthetic data, limited flow features, no temporal/behavioral features.

import pandas as pd, joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix

df = pd.read_csv("mouna_sensor_dataset.csv")
# Excluded on purpose: ids, scenario and lat/lon (they would leak or bias the label).
# Signed axes are excluded because they depend on how the card happens to hang.
FEATURES = ["acc_peak_g","acc_std_g","gyro_peak_dps","mm_radial_velocity_mps","mm_range_m",
            "mm_aoa_deg","gps_fix","gps_speed_mps","gsm_connected","ble_connected","distress_audio"]
X = df[FEATURES].fillna(-1)
tr, te = df.split == "train", df.split == "test"
m = RandomForestClassifier(n_estimators=200, min_samples_leaf=3, class_weight="balanced", random_state=0)
m.fit(X[tr], df.label[tr])
pred = m.predict(X[te])
print(classification_report(df.label[te], pred, digits=3))
print(confusion_matrix(df.label[te], pred))
err = df[te].assign(wrong=pred != df.label[te]).groupby("scenario").wrong.mean()
print(err.sort_values(ascending=False).round(3))
joblib.dump({"model": m, "features": FEATURES}, "sensor_model.joblib")

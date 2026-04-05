from kafka import KafkaConsumer
import json
import sqlite3
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import warnings
warnings.filterwarnings("ignore")

DB = r"E:\Fraud Detection\real-time-fraud-detection\fraud.db"
TOPIC = "creditcardTransaction"

print("Loading training data and training model...")

cols = ['cc_num','first','last','trans_num','trans_date','trans_time',
        'unix_time','category','merchant','amt','merch_lat','merch_long','is_fraud']

df = pd.read_csv(
    r"E:\Fraud Detection\real-time-fraud-detection\Creditcard Producer\src\main\resources\transactions.csv",
    header=None, names=cols
)

le_cat = LabelEncoder()
le_mer = LabelEncoder()
df['category_enc'] = le_cat.fit_transform(df['category'])
df['merchant_enc'] = le_mer.fit_transform(df['merchant'])

features = ['amt','merch_lat','merch_long','category_enc','merchant_enc']
X = df[features]
y = df['is_fraud']

model = RandomForestClassifier(n_estimators=50, random_state=42)
model.fit(X, y)
print("Model trained!\n")

consumer = KafkaConsumer(
    TOPIC,
    bootstrap_servers='localhost:9092',
    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
    auto_offset_reset='earliest',
    group_id='fraud-detector-2',
    consumer_timeout_ms=-1
)

print("Listening for transactions...\n")

fraud_count = 0
legit_count = 0

for message in consumer:
    row = message.value
    try:
        cat_enc = le_cat.transform([row['category']])[0] if row['category'] in le_cat.classes_ else 0
        mer_enc = le_mer.transform([row['merchant']])[0] if row['merchant'] in le_mer.classes_ else 0

        input_df = pd.DataFrame([[
            float(row['amt']),
            float(row['merch_lat']),
            float(row['merch_long']),
            cat_enc,
            mer_enc
        ]], columns=features)

        prediction = model.predict(input_df)[0]

        conn = sqlite3.connect(DB)
        conn.execute('UPDATE transactions SET prediction=? WHERE trans_num=?',
                     (int(prediction), row['trans_num']))
        conn.commit()
        conn.close()

        if prediction == 1:
            fraud_count += 1
            print(f"[FRAUD]  cc={row['cc_num']}  amt=${row['amt']}  merchant={row['merchant']}")
        else:
            legit_count += 1

        total = fraud_count + legit_count
        if total % 100 == 0:
            print(f"--- Processed {total} | Fraud: {fraud_count} | Legit: {legit_count} ---")

    except Exception as e:
        print(f"Error: {e}")

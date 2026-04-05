from kafka import KafkaProducer
import pandas as pd
import json
import time

producer = KafkaProducer(
    bootstrap_servers='localhost:9092',
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

file_path = r"E:\Fraud Detection\real-time-fraud-detection\Creditcard Producer\src\main\resources\transactions.csv"

cols = ['cc_num','first','last','trans_num','trans_date','trans_time',
        'unix_time','category','merchant','amt','merch_lat','merch_long','is_fraud']

df = pd.read_csv(file_path, header=None, names=cols)

print("Starting to send data...\n")

for i, (_, row) in enumerate(df.iterrows()):
    data = row.to_dict()
    producer.send('creditcardTransaction', value=data)
    if i % 100 == 0:
        print(f"Sent {i} records")
    time.sleep(0.05)

producer.flush()
print("\nAll data sent successfully!")

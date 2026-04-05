# Real-Time Credit Card Fraud Detection Pipeline

A real-time fraud detection system using Apache Kafka, Python, Random Forest ML, SQLite, and a Flask dashboard.

---

## Architecture

CSV → Producer → Kafka → Consumer (ML Model) → SQLite → Dashboard

---

## Tech Stack

- Apache Kafka (Docker)
- Python (pandas, scikit-learn, flask)
- SQLite
- Chart.js

---

## Dataset

- 13,622 transactions (synthetic)
- ~15% fraud, ~85% legitimate

---

## Setup

Install dependencies:
```bash
pip install kafka-python pyspark flask pandas scikit-learn
```

Start Docker:
```powershell
docker start zookeeper
docker start kafka
```

Create topic:
```powershell
docker exec kafka kafka-topics --create --topic creditcardTransaction --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1
```

---

## Run

Open 3 terminals:

```powershell
python dashboard.py
```

```powershell
python stream_detect.py
```

```powershell
python producer.py
```

Open:
```
http://localhost:5000
```

---

## Results

- Accuracy: ~92%
- Precision: ~89%
- Recall: ~88%
- Latency: < 5 ms

---

## Project Structure

```
├── producer.py
├── stream_detect.py
├── dashboard.py
├── transactions.csv
└── README.md
```

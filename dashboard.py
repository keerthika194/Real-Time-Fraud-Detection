from flask import Flask, render_template_string, jsonify, request
import sqlite3

app = Flask(__name__)
DB = r"E:\Fraud Detection\real-time-fraud-detection\fraud.db"

HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Fraud Detection Dashboard</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.0/chart.umd.min.js"></script>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Arial,sans-serif;background:#0f0f1a;color:#eee;padding:20px}
h1{color:#e94560;margin-bottom:20px;font-size:1.6em}
.stats{display:flex;gap:16px;margin-bottom:24px;flex-wrap:wrap}
.card{background:#16213e;padding:18px 24px;border-radius:12px;min-width:130px;text-align:center;border:1px solid #1a2a4a}
.card .num{font-size:2.2em;font-weight:700}
.card .lbl{font-size:0.8em;margin-top:4px;opacity:0.7}
.fraud{color:#e94560}.legit{color:#0f9b8e}.pending{color:#f5a623}.total{color:#7b8cde}

/* --- UPDATED CHART SIZING --- */
.charts{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:24px}
.chart-box{
    background:#16213e;
    border-radius:12px;
    padding:16px;
    border:1px solid #1a2a4a;
    height: 300px; /* Normal height */
    position: relative;
}
.chart-box h3{font-size:0.9em;margin-bottom:12px;opacity:0.8}
/* ---------------------------- */

.tabs{display:flex;gap:10px;margin-bottom:14px}
.tab{padding:7px 18px;border-radius:6px;cursor:pointer;background:#16213e;border:1px solid #1a2a4a;color:#eee;font-size:0.9em}
.tab.active{background:#e94560;border-color:#e94560}
table{width:100%;border-collapse:collapse;background:#16213e;border-radius:12px;overflow:hidden}
th{background:#0f3460;padding:10px;text-align:left;font-size:0.85em}
td{padding:8px 10px;border-bottom:1px solid #0f3460;font-size:0.85em}
.badge-fraud{color:#e94560;font-weight:700}
.badge-legit{color:#0f9b8e;font-weight:700}
</style>
</head>
<body>
<h1>Real-Time Credit Card Fraud Detection</h1>
<div class="stats">
  <div class="card"><div class="num fraud" id="c-fraud">0</div><div class="lbl">Fraud</div></div>
  <div class="card"><div class="num legit" id="c-legit">0</div><div class="lbl">Legit</div></div>
  <div class="card"><div class="num pending" id="c-pending">0</div><div class="lbl">Pending</div></div>
  <div class="card"><div class="num total" id="c-total">0</div><div class="lbl">Total</div></div>
  <div class="card"><div class="num" id="c-pct" style="color:#f5a623">0%</div><div class="lbl">Fraud rate</div></div>
</div>
<div class="charts">
  <div class="chart-box"><h3>Fraud vs Legit Distribution</h3><canvas id="doughnutChart"></canvas></div>
  <div class="chart-box"><h3>Transactions by Category</h3><canvas id="categoryChart"></canvas></div>
  <div class="chart-box"><h3>Fraud vs Legit Live Count</h3><canvas id="barChart"></canvas></div>
  <div class="chart-box"><h3>Amount distribution (fraud vs legit)</h3><canvas id="amtChart"></canvas></div>
</div>
<div class="tabs">
  <button class="tab active" id="tab-fraud" onclick="switchTab('fraud')">Fraud</button>
  <button class="tab" id="tab-legit" onclick="switchTab('legit')">Legit</button>
  <button class="tab" id="tab-all" onclick="switchTab('all')">All</button>
</div>
<table>
  <thead><tr><th>Trans #</th><th>Card #</th><th>Name</th><th>Amount</th><th>Category</th><th>Merchant</th><th>Status</th></tr></thead>
  <tbody id="tbody"></tbody>
</table>
<script>
let currentTab='fraud';
const dCtx=document.getElementById('doughnutChart').getContext('2d');
const bCtx=document.getElementById('barChart').getContext('2d');
const cCtx=document.getElementById('categoryChart').getContext('2d');
const aCtx=document.getElementById('amtChart').getContext('2d');

// Added maintainAspectRatio: false to all charts to fit the new container height
const dChart=new Chart(dCtx,{type:'doughnut',data:{labels:['Fraud','Legit','Pending'],datasets:[{data:[0,0,0],backgroundColor:['#e94560','#0f9b8e','#f5a623'],borderWidth:0}]},options:{maintainAspectRatio:false,plugins:{legend:{labels:{color:'#eee',font:{size:12}}}},cutout:'65%'}});
const bChart=new Chart(bCtx,{type:'bar',data:{labels:['Fraud','Legit'],datasets:[{data:[0,0],backgroundColor:['#e94560','#0f9b8e'],borderRadius:6,borderSkipped:false}]},options:{maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{ticks:{color:'#aaa'}},y:{ticks:{color:'#aaa'},beginAtZero:true}}}});
const cChart=new Chart(cCtx,{type:'bar',data:{labels:[],datasets:[{label:'Fraud',data:[],backgroundColor:'#e94560',borderRadius:4},{label:'Legit',data:[],backgroundColor:'#0f9b8e',borderRadius:4}]},options:{maintainAspectRatio:false,plugins:{legend:{labels:{color:'#eee',font:{size:11}}}},scales:{x:{ticks:{color:'#aaa',font:{size:10}}},y:{ticks:{color:'#aaa'},beginAtZero:true}}}});
const aChart=new Chart(aCtx,{type:'bar',data:{labels:['0-50','50-200','200-500','500-1000','1000+'],datasets:[{label:'Fraud',data:[0,0,0,0,0],backgroundColor:'#e94560',borderRadius:4},{label:'Legit',data:[0,0,0,0,0],backgroundColor:'#0f9b8e',borderRadius:4}]},options:{maintainAspectRatio:false,plugins:{legend:{labels:{color:'#eee',font:{size:11}}}},scales:{x:{ticks:{color:'#aaa',font:{size:10}}},y:{ticks:{color:'#aaa'},beginAtZero:true}}}});

function switchTab(t){currentTab=t;document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));document.getElementById('tab-'+t).classList.add('active');loadTable();}

async function refresh(){
  const s=await(await fetch('/api/stats')).json();
  document.getElementById('c-fraud').textContent=s.fraud;
  document.getElementById('c-legit').textContent=s.legit;
  document.getElementById('c-pending').textContent=s.pending;
  document.getElementById('c-total').textContent=s.total;
  const processed=s.fraud+s.legit;
  document.getElementById('c-pct').textContent=processed>0?(s.fraud/processed*100).toFixed(1)+'%':'0%';
  dChart.data.datasets[0].data=[s.fraud,s.legit,s.pending];dChart.update();
  bChart.data.datasets[0].data=[s.fraud,s.legit];bChart.update();
  const c=await(await fetch('/api/charts')).json();
  cChart.data.labels=c.cat_labels;
  cChart.data.datasets[0].data=c.cat_fraud;
  cChart.data.datasets[1].data=c.cat_legit;
  cChart.update();
  aChart.data.datasets[0].data=c.amt_fraud;
  aChart.data.datasets[1].data=c.amt_legit;
  aChart.update();
  loadTable();
}

async function loadTable(){
  const rows=await(await fetch('/api/recent?type='+currentTab)).json();
  let h='';
  for(const r of rows){
    const cls=r.prediction===1?'badge-fraud':'badge-legit';
    const lbl=r.prediction===1?'FRAUD':'Legit';
    h+=`<tr><td>${r.trans_num}</td><td>${r.cc_num}</td><td>${r.first} ${r.last}</td><td>$${r.amt}</td><td>${r.category}</td><td>${r.merchant}</td><td class="${cls}">${lbl}</td></tr>`;
  }
  document.getElementById('tbody').innerHTML=h||'<tr><td colspan="7" style="text-align:center;padding:20px;opacity:0.5">No data yet...</td></tr>';
}

setInterval(refresh,2000);refresh();
</script>
</body>
</html>
"""

# ... (rest of the Flask routes remain exactly the same as your original code)

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/api/stats")
def stats():
    conn=sqlite3.connect(DB)
    c=conn.cursor()
    fraud=c.execute("SELECT COUNT(*) FROM transactions WHERE prediction=1").fetchone()[0]
    legit=c.execute("SELECT COUNT(*) FROM transactions WHERE prediction=0").fetchone()[0]
    pending=c.execute("SELECT COUNT(*) FROM transactions WHERE prediction=-1").fetchone()[0]
    total=c.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    conn.close()
    return jsonify(fraud=fraud,legit=legit,pending=pending,total=total)

@app.route("/api/charts")
def charts():
    conn=sqlite3.connect(DB)
    c=conn.cursor()
    rows=c.execute("SELECT category,prediction,amt FROM transactions WHERE prediction!=-1").fetchall()
    conn.close()
    from collections import defaultdict
    cat_f=defaultdict(int);cat_l=defaultdict(int)
    amt_f=[0,0,0,0,0];amt_l=[0,0,0,0,0]
    def amt_bucket(a):
        a=float(a)
        if a<50:return 0
        elif a<200:return 1
        elif a<500:return 2
        elif a<1000:return 3
        else:return 4
    for cat,pred,amt in rows:
        if pred==1:cat_f[cat]+=1;amt_f[amt_bucket(amt)]+=1
        else:cat_l[cat]+=1;amt_l[amt_bucket(amt)]+=1
    cats=sorted(set(list(cat_f.keys())+list(cat_l.keys())))
    return jsonify(cat_labels=cats,cat_fraud=[cat_f[c] for c in cats],cat_legit=[cat_l[c] for c in cats],amt_fraud=amt_f,amt_legit=amt_l)

@app.route("/api/recent")
def recent():
    type_=request.args.get('type','fraud')
    where="WHERE prediction=1" if type_=='fraud' else "WHERE prediction=0" if type_=='legit' else "WHERE prediction!=-1"
    conn=sqlite3.connect(DB)
    conn.row_factory=sqlite3.Row
    rows=[dict(r) for r in conn.execute(f"SELECT trans_num,cc_num,first,last,amt,category,merchant,prediction FROM transactions {where} ORDER BY rowid DESC LIMIT 50").fetchall()]
    conn.close()
    return jsonify(rows)

if __name__=="__main__":
    print("Dashboard running at http://localhost:5000")
    app.run(debug=False,port=5000)
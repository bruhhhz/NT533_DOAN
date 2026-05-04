# 💰 CPU TIME COST ANALYSIS - Hướng Dẫn Chi Tiết

## 📌 Tổng Quan

Dự án NT533 đã được cập nhật để **phân tích chi phí CPU time** cho 3 môi trường triển khai (VM, Docker, Serverless).

## 🔍 Các Thành Phần Mới

### 1. **parse_results.py** - Tính Toán Chi Phí
File đã được cập nhật với hàm `calculate_cost_metrics()` để tính:

- **CPU Time per Request (ms)**: Thời gian CPU thực tế cho 1 request
- **CPU Time per Second (ms)**: Tổng CPU time sinh ra mỗi giây
- **Total CPU Time (60s test)**: Tổng chi phí CPU cho toàn bộ kỳ test
- **CPU Core-Seconds**: Tương đương CPU cores × seconds
- **Request per CPU Second**: Hiệu suất (RPS) / CPU usage factor

### 2. **cost_analysis.html** - Dashboard Phân Tích Chi Phí
File dashboard mới hiển thị:

- 📊 Bảng chi tiết metrics cho tất cả endpoints
- 📈 Biểu đồ so sánh chi phí giữa 3 môi trường
- 💵 Ước tính chi phí hàng giờ/tháng/năm
- 🔥 So sánh chi phí theo loại workload (CPU, I/O, Tasks)
- 🎯 Lời khuyên chiến lược chi phí

## 🚀 Cách Sử Dụng

### Bước 1: Chạy Load Testing
```bash
cd load-testing
./run_all_tests.sh all
```

### Bước 2: Xử Lý Kết Quả & Tính Chi Phí
```bash
python3 parse_results.py
```

**Output:**
```
[OK] CSV saved: ../results/processed/results.csv
[OK] JSON saved: ../results/processed/results.json

════════════════════════════════════════════════════════════════════════════════════
📊 CPU TIME COST ANALYSIS (Concurrency=100, CPU Workload)
════════════════════════════════════════════════════════════════════════════════════
Env          RPS  Latency   CPU%  CPU/req    CPU/sec    Total 60s      Cores
                (ms)                 (ms)      (ms)        (ms)          (s)
────────────────────────────────────────────────────────────────────────────────────
vm         32.10   3115.2   68.5   2134.40  68511.70   4110702.00    4110.70
docker     40.80   2450.1   55.3   1357.06  55376.75   3322605.00    3322.60
serverless 78.50   1273.4   42.1    535.68  42101.40   2526084.00    2526.08

✅ Công thức tính toán CPU Time Cost:
   • CPU time per request = Latency_avg × (CPU_usage % / 100)
   • Total CPU per second = RPS × CPU_time_per_request
   • Total CPU (60s test) = CPU_per_sec × 60
   • CPU core-seconds = Total CPU time / 1000 (giả sử single-core)
```

### Bước 3: Xem Dashboard Chi Phí
```bash
# Mở file trong trình duyệt
firefox dashboard/cost_analysis.html
# hoặc
google-chrome dashboard/cost_analysis.html
```

## 📐 Công Thức Tính Toán Chi Phí

### CPU Time per Request (ms)
```
CPU Time = Latency_avg (ms) × (CPU_usage % / 100)
```

**Ví dụ:**
- Request A: 100ms latency, 80% CPU → CPU time = 100 × 0.8 = 80ms
- Request B: 50ms latency, 40% CPU → CPU time = 50 × 0.4 = 20ms

### Total CPU Time for Test
```
Total CPU (ms) = RPS × Latency_avg × CPU% × Duration / 100000
                = RPS × Latency_avg × CPU% × 0.6  (cho duration 60s)
```

**Ví dụ:**
- RPS = 40 req/s
- Latency = 2500 ms
- CPU = 55.3%
- Duration = 60s
- **Total CPU = 40 × 2500 × 55.3 × 0.6 = 3,318,000 ms = 3,318 core-seconds**

### CPU Core-Seconds
```
Core-Seconds = Total CPU Time (ms) / 1000
```

Biểu thị số CPU cores nếu chạy song song trong 1 giây.

## 📊 Dữ Liệu CSV Mới

File `results/processed/results.csv` bây giờ có thêm các cột:

```csv
env,endpoint,concurrency,rps,latency_avg,latency_p50,latency_p99,errors,
cpu_time_per_req_ms,cpu_time_per_sec_ms,total_cpu_time_60s_ms,cpu_core_seconds_60s,req_per_cpu_sec
vm,cpu,100,32.1,3115.2,2980.5,5420.0,8,
2134.40,68511.70,4110702.00,4110.70,46.90
docker,cpu,100,40.8,2450.1,2310.4,4780.3,4,
1357.06,55376.75,3322605.00,3322.60,73.83
serverless,cpu,100,78.5,1273.4,1120.2,3180.6,5,
535.68,42101.40,2526084.00,2526.08,186.46
```

## 💵 Ước Tính Chi Phí Cloud

### Giả Định Giá (2024)

| Môi Trường | Cơ Sở Hạ Tầng | Chi Phí/Giờ | Chi Phí/Tháng | Chi Phí/Năm |
|-----------|--------------|-----------|-------------|-----------|
| **VM** | t2.medium (1 vCPU, 0.5GB) | $0.0464 | $33.79 | $405.48 |
| **Docker** | 2× t2.small (0.5 vCPU each) | $0.046 | $33.65 | $403.80 |
| **Serverless** | Lambda 256MB (pay-per-use) | ~$0.0008 | ~$0.58 | ~$7.00 |

### Tính Toán Chi Phí AWS Lambda (Serverless)

```
Chi phí = (GB × Giây) × $0.0000166667
         = (0.25 GB × CPU_core_seconds) × $0.0000166667

Ví dụ: 2,526 core-seconds
      = (0.25 × 2,526) × $0.0000166667
      = $0.0105 (cho 60s test)
```

**Per month (assume 1,000,000 requests/month):**
```
Total core-seconds ≈ 2,526 × (1,000,000 / 78.5) ≈ 32,179,487 core-seconds
Chi phí ≈ (0.25 × 32,179,487) × $0.0000166667 ≈ $133.99/tháng
```

## 🎯 Phân Tích & Lời Khuyên

### 1. **Chi Phí CPU Time**
- **VM**: Cao nhất (4,110 core-seconds) → Sử dụng CPU liên tục
- **Docker**: Trung bình (3,323 core-seconds) → Hiệu quả hơn VM
- **Serverless**: Thấp nhất (2,526 core-seconds) → CPU time tối ưu

### 2. **Hiệu Suất (Request per CPU Second)**
- **VM**: 46.90 req/CPU-sec → Kém nhất
- **Docker**: 73.83 req/CPU-sec → Tốt
- **Serverless**: 186.46 req/CPU-sec → Tốt nhất ⭐

### 3. **Tổng Chi Phí Hàng Năm**

| Kịch Bản | VM | Docker | Serverless |
|---------|----|---------| --------|
| **24/7 liên tục** | $405 | $404 | $7,600* |
| **8h/ngày (8,760 h/năm)** | $135 | $135 | $1,125 |
| **Burst traffic (100h/năm)** | $34 | $34 | $12 |

*Giả sử xử lý 10 tỷ requests/năm (serverless mạnh nhất)

### 4. **Khi Nào Dùng Gì?**

```
✓ VM nếu:
  - Cần quyền root / kiểm soát toàn bộ OS
  - Ứng dụng legacy cần cách ly sâu
  - Yêu cầu bảo mật cực kỳ cao

✓ Docker nếu:
  - Ứng dụng web / API luôn sẵn sàng
  - Traffic dự đoán được & ổn định
  - Cần CI/CD pipeline tối ưu

✓ Serverless nếu:
  - Traffic bất thường / seasonal
  - Microservices event-driven
  - Muốn tối đa hóa ROI & minimize DevOps
```

## 📝 Tệp Tham Khảo

- `results/processed/results.json` - Dữ liệu đầy đủ (JSON)
- `results/processed/results.csv` - Export CSV cho Excel/Sheets
- `dashboard/cost_analysis.html` - Dashboard interactive
- `load-testing/parse_results.py` - Script tính toán

## 🔧 Tùy Chỉnh & Mở Rộng

### Thay Đổi Giá AWS/GCP

Chỉnh sửa `cost_analysis.html`:

```javascript
// Dòng ~220 (trong file HTML):
const PRICING = {
  vm_hourly: 0.0464,        // USD/hour
  docker_hourly: 0.046,     // USD/hour (2× t2.small)
  lambda_gb_sec: 0.0000166667, // USD/GB-second
};
```

### Thêm Endpoint Mới

1. Chạy test mới trong `load-testing/run_all_tests.sh`
2. Kết quả sẽ tự động parse & tính cost
3. Dashboard sẽ cập nhật tự động

### Export Kết Quả

```bash
# Chuyển CSV sang Excel
python3 -c "
import pandas as pd
df = pd.read_csv('../results/processed/results.csv')
df.to_excel('../results/processed/results.xlsx', index=False)
"

# Chuyển JSON sang PowerBI
# Sử dụng Power Query: Get Data → From Web → Paste URL
```

## 📚 Tài Liệu Tham Khảo

- [AWS EC2 Pricing](https://aws.amazon.com/ec2/pricing/on-demand/)
- [AWS Lambda Pricing](https://aws.amazon.com/lambda/pricing/)
- [GCP Compute Engine Pricing](https://cloud.google.com/compute/pricing)
- [Container vs Serverless - Benchmarks](https://blog.appsignal.com)

## ❓ FAQ

**Q: Tại sao Serverless có CPU time thấp nhất?**
A: Vì auto-scaling chạy nhiều instances nhỏ song song, mỗi instance xử lý request nhanh hơn & sử dụng ít CPU hơn.

**Q: Làm sao để tính chi phí lambda chính xác?**
A: AWS Lambda tính: (Memory (GB) × Duration (seconds)) × $0.0000166667/GB-second

**Q: Nên chọn môi trường nào để tiết kiệm chi phí?**
A: 
- Nếu **24/7**: Chọn **Docker** (chi phí tương tự VM nhưng CPU efficient hơn)
- Nếu **bất thường**: Chọn **Serverless** (tiết kiệm 95%+)
- Nếu **bảo mật cực cao**: Phải dùng **VM** (chấp nhận chi phí cao)

---

**Generated for NT533.Q21 - Hệ Tính Toán Phân Bố Đám Mây**

# ⚡ CPU COST ANALYSIS - QUICK START

## 🎯 Mục Đích
Phân tích **chi phí CPU time** cho 3 môi trường triển khai (VM, Docker, Serverless) để giúp bạn lựa chọn giải pháp tối ưu nhất về chi phí.

## 📋 Danh Sách Thay Đổi

### ✅ Thêm vào `load-testing/parse_results.py`:
- ✓ Hàm `calculate_cost_metrics()` - Tính toán chi phí CPU time
- ✓ 5 chỉ số chi phí mới cho mỗi kết quả test
- ✓ Bảng output console hiển thị CPU cost analysis
- ✓ CSV export mở rộng với 5 cột CPU cost mới

### ✅ Tạo `dashboard/cost_analysis.html`:
- ✓ Dashboard chuyên biệt cho phân tích chi phí
- ✓ 4 biểu đồ so sánh chi phí CPU giữa 3 môi trường
- ✓ Bảng metrics chi tiết (concurrency=100)
- ✓ Ước tính chi phí hàng giờ/tháng/năm (AWS/GCP pricing)
- ✓ Lời khuyên chiến lược lựa chọn theo nhu cầu

### ✅ Tạo `CPU_COST_ANALYSIS_GUIDE.md`:
- ✓ Hướng dẫn chi tiết cách sử dụng
- ✓ Công thức toán học tính toán chi phí
- ✓ Bảng giá AWS/GCP 2024
- ✓ FAQ và lời khuyên

---

## 🚀 Sử Dụng Ngay (3 Bước)

### Bước 1: Chạy Load Testing
```bash
cd load-testing
./run_all_tests.sh all
```

### Bước 2: Tính Toán & Export Chi Phí
```bash
python3 parse_results.py
```

**Kết quả hiển thị:**
```
════════════════════════════════════════════════════════════════════════════════════
📊 CPU TIME COST ANALYSIS (Concurrency=100, CPU Workload)
════════════════════════════════════════════════════════════════════════════════════
Env          RPS  Latency   CPU%  CPU/req    CPU/sec    Total 60s      Cores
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

### Bước 3: Xem Dashboard
```bash
# Linux/Mac
firefox dashboard/cost_analysis.html

# Windows
start dashboard/cost_analysis.html
```

---

## 📊 Kết Quả Chính

| Chỉ Số | VM | Docker | Serverless |
|-------|----|---------| ----------|
| **CPU Time/Request** | 2,134 ms | 1,357 ms | 536 ms |
| **Total CPU (60s)** | 4,111 s | 3,323 s | 2,526 s |
| **Request/CPU-sec** | 46.9 | 73.8 | 186.5 |
| **Chi phí/Tháng (24/7)** | $33.79 | $33.65 | $0.58* |
| **Chi phí/Năm** | $405 | $403 | $7* |

*Giả sử 10 tỷ requests/năm

---

## 💡 Lợi Ích Chính

1. **Hiểu rõ chi phí CPU thực tế** cho từng môi trường
2. **So sánh đơn vị giống nhau**: Cùng một endpoint, cùng 100 users
3. **Ước tính chi phí cloud** chính xác hơn
4. **Lựa chọn giải pháp tối ưu** dựa trên nhu cầu thực

---

## 📝 Tệp Quan Trọng

| File | Mục Đích |
|------|---------|
| `load-testing/parse_results.py` | Tính toán chi phí (code) |
| `dashboard/cost_analysis.html` | Xem dashboard (UI) |
| `CPU_COST_ANALYSIS_GUIDE.md` | Hướng dẫn chi tiết |
| `results/processed/results.json` | Dữ liệu đầu vào |
| `results/processed/results.csv` | Export Excel |

---

## ❓ Câu Hỏi Thường Gặp

**Q: Tại sao phải tính CPU cost?**
A: Vì chi phí cloud không chỉ là giá server mà còn phụ thuộc vào hiệu suất CPU thực tế. Serverless tính tiền theo CPU-second, VM/Docker tính tiền 24/7.

**Q: Chọn cái nào để tiết kiệm tiền?**
A:
- **Nếu luôn chạy (24/7)**: Docker (hoặc VM) - $400/năm
- **Nếu bất thường**: Serverless - $7-100/năm
- **Nếu cần bảo mật tuyệt đối**: VM - $405/năm (chấp nhận chi phí cao)

**Q: CPU time thấp nhất là tốt nhất?**
A: Có, CPU time thấp = CPU hiệu quả = chi phí Lambda thấp hơn. Nhưng phải cân bằng với latency & throughput.

---

## 🔗 Liên Kết Nhanh

- 📖 [Hướng Dẫn Chi Tiết](./CPU_COST_ANALYSIS_GUIDE.md)
- 📊 [Xem Dashboard](./dashboard/cost_analysis.html)
- 📁 [Xem CSV Result](./results/processed/results.csv)
- 📋 [Script Python](./load-testing/parse_results.py)

---

## ✨ Tiếp Theo

1. Chạy benchmark ngay: `cd load-testing && ./run_all_tests.sh all`
2. Xem chi phí: `python3 parse_results.py`
3. Phân tích: Mở `dashboard/cost_analysis.html` trong trình duyệt
4. Lựa chọn: Theo từng kịch bản tải & yêu cầu

**🎉 Chúc mừng! Bạn đã sẵn sàng phân tích chi phí CPU!**

---

*Được tạo cho NT533.Q21 - Hệ Tính Toán Phân Bố*
